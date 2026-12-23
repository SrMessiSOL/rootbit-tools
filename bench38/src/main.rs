use litesvm::LiteSVM;
use solana_account::{Account, ReadableAccount};
use solana_address::Address;
use solana_instruction::{AccountMeta as M, Instruction};
use solana_keypair::Keypair;
use solana_signer::Signer;
use solana_transaction::Transaction;
fn store(vm: &mut LiteSVM, key: Address, owner: Address, data: Vec<u8>) {
    vm.set_account(
        key,
        Account {
            owner,
            data,
            lamports: 10000000,
            rent_epoch: u64::MAX,
            ..Default::default()
        },
    )
    .unwrap();
}
fn main() {
    let count: u64 = std::env::args().nth(1).unwrap().parse().unwrap();
    for name in std::env::args().skip(2) {
        let pid = Address::from([42; 32]);
        let payer = Keypair::new_from_array([7; 32]);
        let user = payer.pubkey();
        let pda = name.starts_with("custody");
        let dynamic = name.starts_with("epoch_");
        let older = name == "epoch_old";
        let modern = dynamic || matches!(name.as_str(), "mint" | "burn" | "fees" | "custody_fees");
        let fee = dynamic || name.ends_with("fees");
        let minting = name == "mint";
        let burn = name == "burn";
        let transfer = !(minting || burn);
        let token: Address = if modern {
            "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        } else {
            "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
        }
        .parse()
        .unwrap();
        let mut vm = LiteSVM::new();
        vm.airdrop(&user, 1000000000).unwrap();
        vm.add_program(
            token,
            &std::fs::read(if modern {
                "spl_token_2022-11.0.0.so"
            } else {
                "spl_token-3.5.0.so"
            })
            .unwrap(),
        )
        .unwrap();
        vm.add_program(
            pid,
            &std::fs::read(format!(
                "{}.root.so",
                if dynamic { "epoch_fee" } else { &name }
            ))
            .unwrap(),
        )
        .unwrap();
        let asset = Address::from([2; 32]);
        let src = Address::from([3; 32]);
        let dst = Address::from([4; 32]);
        if matches!(name.as_str(), "stake" | "swap" | "repay" | "fill") {
            market(vm, pid, payer, token, &name, count);
            continue;
        }
        let mut metas = vec![M::new_readonly(user, true)];
        let owner = if pda {
            let key = Address::find_program_address(&[b"vault", user.as_ref()], &pid).0;
            store(&mut vm, key, pid, vec![]);
            metas.push(M::new_readonly(key, false));
            key
        } else {
            user
        };
        let mut mint = vec![0; 82];
        mint[0] = 1;
        mint[4..36].copy_from_slice(user.as_ref());
        mint[36..44].copy_from_slice(&2000000u64.to_le_bytes());
        mint[44] = 6;
        mint[45] = 1;
        if fee {
            mint.resize(278, 0);
            mint[165] = 1;
            mint[166] = 1;
            mint[168] = 108;
            for off in [242, 260] {
                mint[off + 8..off + 16].copy_from_slice(&100u64.to_le_bytes());
                mint[off + 16] = 25;
            }
            if dynamic {
                mint[258..260].copy_from_slice(&325u16.to_le_bytes());
                mint[260..268].copy_from_slice(&u64::from(older).to_le_bytes());
            }
        }
        store(&mut vm, asset, token, mint);
        metas.push(if transfer {
            M::new_readonly(asset, false)
        } else {
            M::new(asset, false)
        });
        for (key, n) in [(src, 1000000u64), (dst, 0)] {
            if key == dst && !transfer {
                continue;
            }
            let mut a = vec![0; 165];
            a[..32].copy_from_slice(asset.as_ref());
            a[32..64].copy_from_slice(owner.as_ref());
            a[64..72].copy_from_slice(&n.to_le_bytes());
            a[108] = 1;
            if fee {
                a.resize(178, 0);
                a[165] = 2;
                a[166] = 2;
                a[168] = 8;
            }
            store(&mut vm, key, token, a);
            metas.push(M::new(key, false));
        }
        if dynamic {
            metas.push(M::new_readonly(
                "SysvarC1ock11111111111111111111111111111111"
                    .parse()
                    .unwrap(),
                false,
            ));
        }
        metas.push(M::new_readonly(token, false));
        let mut total = 0;
        let mut max = 0;
        for i in 0..count + 2 {
            let qty = 1 + (i * 7919) % 999983;
            let expected = if fee {
                ((qty * if older { 325 } else { 25 } + 9999) / 10000).min(100)
            } else {
                0
            };
            let mut data = qty.to_le_bytes().to_vec();
            data.push(if i == count { 7 } else { 6 });
            if fee && !dynamic {
                data.extend((expected + u64::from(i == count + 1)).to_le_bytes());
            }
            if (!fee || dynamic) && i == count + 1 {
                data[..8].fill(0);
            }
            let ix = Instruction {
                program_id: pid,
                accounts: metas.clone(),
                data,
            };
            let tx = Transaction::new_signed_with_payer(
                &[ix],
                Some(&user),
                &[&payer],
                vm.latest_blockhash(),
            );
            let result = vm.simulate_transaction(tx);
            if i >= count {
                assert!(result.is_err());
                continue;
            }
            let result = result.unwrap_or_else(|e| panic!("{name} {i} {e:?}"));
            let read = |key, offset: usize| {
                u64::from_le_bytes(
                    result
                        .post_accounts
                        .iter()
                        .find(|p| p.0 == key)
                        .unwrap()
                        .1
                        .data()[offset..offset + 8]
                        .try_into()
                        .unwrap(),
                )
            };
            assert_eq!(
                read(src, 64),
                if minting {
                    1000000 + qty
                } else {
                    1000000 - qty
                }
            );
            if transfer {
                assert_eq!(read(dst, 64), qty - expected);
            } else {
                assert_eq!(
                    read(asset, 36),
                    if burn { 2000000 - qty } else { 2000000 + qty }
                );
            }
            if fee {
                assert_eq!(read(dst, 170), expected);
            }
            let cu = result.meta.compute_units_consumed;
            total += cu;
            max = max.max(cu);
        }
        println!("{name},{count},{total},{max},2");
    }
}

fn market(mut vm: LiteSVM, pid: Address, payer: Keypair, token: Address, name: &str, count: u64) {
    let user = payer.pubkey();
    let state = Address::find_program_address(&[b"vault", user.as_ref()], &pid).0;
    let keys = [3u8, 4, 5, 6].map(|b| Address::from([b; 32]));
    let mut ledger = 43u64.to_le_bytes().to_vec();
    ledger.extend(user.as_ref());
    ledger.extend(250000u64.to_le_bytes());
    ledger.extend(keys[0].as_ref());
    ledger.extend(keys[2].as_ref());
    store(&mut vm, state, pid, ledger);
    let mut metas = vec![M::new_readonly(user, true), M::new(state, false)];
    for (i, k) in keys.iter().enumerate() {
        let mut a = vec![0; 165];
        a[..32].fill(77 + (i / 2) as u8);
        a[32..64].copy_from_slice(if i % 2 == 0 {
            state.as_ref()
        } else {
            user.as_ref()
        });
        a[64..72].copy_from_slice(&[250000u64, 1000000, 750000, 100][i].to_le_bytes());
        a[108] = 1;
        store(&mut vm, *k, token, a);
        metas.push(M::new(*k, false));
    }
    metas.push(M::new_readonly(token, false));
    let mut total = 0;
    let mut max = 0;
    for i in 0..count + 2 {
        let n = (1 + (i * 7919) % 100000) * if name == "fill" { 10 } else { 1 };
        let (q, v) = match name {
            "swap" => (
                750000 * n * 997 / (250000000 + n * 997),
                250000 + n * 3 / 1000,
            ),
            "stake" => (n, 250000 + n),
            "repay" => (n * 3, 250000 - n),
            "fill" => (n / 10, 250000 - n / 10),
            _ => unreachable!(),
        };
        let data = [
            1u64,
            if i == count { 0 } else { n },
            if i == count + 1 { q + 1 } else { q },
        ]
        .into_iter()
        .flat_map(u64::to_le_bytes)
        .collect();
        let ix = Instruction {
            program_id: pid,
            accounts: metas.clone(),
            data,
        };
        let tx = Transaction::new_signed_with_payer(
            &[ix],
            Some(&user),
            &[&payer],
            vm.latest_blockhash(),
        );
        let result = vm.simulate_transaction(tx);
        if i >= count {
            assert!(result.is_err());
            continue;
        }
        let sim = result.unwrap_or_else(|e| panic!("{name} {i} {e:?}"));
        let read = |key, offset: usize| {
            u64::from_le_bytes(
                sim.post_accounts
                    .iter()
                    .find(|p| p.0 == key)
                    .unwrap()
                    .1
                    .data()[offset..offset + 8]
                    .try_into()
                    .unwrap(),
            )
        };
        assert_eq!(read(state, 40), v);
        for (k, expected) in keys
            .iter()
            .zip([250000 + n, 1000000 - n, 750000 - q, 100 + q])
        {
            assert_eq!(read(*k, 64), expected);
        }
        let cu = sim.meta.compute_units_consumed;
        total += cu;
        max = max.max(cu);
    }
    println!("{name},{count},{total},{max},2");
}
