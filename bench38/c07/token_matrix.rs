use litesvm::LiteSVM;
use solana_account::Account;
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
// Offline conformance only. Keep these transactions out of the CU ranking.
fn put(data: &mut [u8], offset: usize, n: u64) {
    data[offset..offset + 8].copy_from_slice(&n.to_le_bytes());
}

fn main() {
    let pid = Address::from([42; 32]);
    let token: Address = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        .parse()
        .unwrap();
    let payer = Keypair::new_from_array([7; 32]);
    let user = payer.pubkey();
    let (mint, src, dst) = (
        Address::from([2; 32]),
        Address::from([3; 32]),
        Address::from([4; 32]),
    );
    for name in ["epoch_old", "epoch_new", "custody_fees"] {
        let custody = name == "custody_fees";
        let old = name == "epoch_old";
        let mut vm = LiteSVM::new();
        vm.airdrop(&user, 1000000000).unwrap();
        vm.add_program(token, &std::fs::read("spl_token_2022-11.0.0.so").unwrap())
            .unwrap();
        vm.add_program(
            pid,
            &std::fs::read(if custody {
                "custody_fees.root.so"
            } else {
                "epoch_fee.root.so"
            })
            .unwrap(),
        )
        .unwrap();
        let mut metas = vec![M::new_readonly(user, true)];
        let authority = if custody {
            let p = Address::find_program_address(&[b"vault", user.as_ref()], &pid).0;
            store(&mut vm, p, pid, vec![]);
            metas.push(M::new_readonly(p, false));
            p
        } else {
            user
        };
        metas.extend([
            M::new_readonly(mint, false),
            M::new(src, false),
            M::new(dst, false),
        ]);
        if !custody {
            metas.push(M::new_readonly(
                "SysvarC1ock11111111111111111111111111111111"
                    .parse()
                    .unwrap(),
                false,
            ));
        }
        metas.push(M::new_readonly(token, false));
        let mut accepted = 0;
        let mut rejected = 0;
        let mut exercise = |mode: &str, qty: u64, rate: u16, cap: u64| {
            let mut asset = vec![0; 278];
            asset[0] = 1;
            asset[4..36].copy_from_slice(user.as_ref());
            put(&mut asset, 36, 2_000_000);
            asset[44] = 6;
            asset[45] = 1;
            asset[165] = 1;
            asset[166] = 1;
            asset[168] = 108;
            for off in [242, 260] {
                let active = (off == 242) == old;
                put(&mut asset, off + 8, if active { cap } else { 17 });
                asset[off + 16..off + 18]
                    .copy_from_slice(&if active { rate } else { 137u16 }.to_le_bytes());
            }
            put(&mut asset, 260, u64::from(old));
            if mode == "no_config" {
                asset.truncate(82);
            }
            let wallet = |amount: u64| {
                let mut d = vec![0; 178];
                d[..32].copy_from_slice(mint.as_ref());
                d[32..64].copy_from_slice(authority.as_ref());
                put(&mut d, 64, amount);
                d[108] = 1;
                d[165] = 2;
                d[166] = 2;
                d[168] = 8;
                d
            };
            let mut from = wallet(1_000_000);
            let mut to = wallet(123);
            put(
                &mut to,
                170,
                if mode == "withheld_overflow" {
                    u64::MAX
                } else {
                    11
                },
            );
            match mode {
                "wrong_mint" => to[0] ^= 1,
                "wrong_authority" => from[32] ^= 1,
                "frozen" => from[108] = 2,
                "missing_amount" => to.truncate(165),
                "balance_overflow" => put(&mut to, 64, u64::MAX),
                _ => {}
            }
            store(&mut vm, mint, token, asset.clone());
            store(&mut vm, src, token, from.clone());
            store(&mut vm, dst, token, to.clone());
            let fee = (qty as u128 * rate as u128)
                .div_ceil(10000)
                .min(cap as u128) as u64;
            let mut data = qty.to_le_bytes().to_vec();
            data.push(if mode == "decimals" { 7 } else { 6 });
            if custody {
                data.extend((fee + u64::from(mode == "fee_mismatch")).to_le_bytes());
            }
            let ix = Instruction {
                program_id: pid,
                accounts: metas.clone(),
                data,
            };
            vm.expire_blockhash();
            let tx = Transaction::new_signed_with_payer(
                &[ix],
                Some(&user),
                &[&payer],
                vm.latest_blockhash(),
            );
            let result = vm.send_transaction(tx);
            if mode == "ok" {
                result.unwrap_or_else(|e| panic!("{name} {qty} {rate} {cap}: {e:?}"));
                put(&mut from, 64, 1_000_000 - qty);
                put(&mut to, 64, 123 + qty - fee);
                put(&mut to, 170, 11 + fee);
                accepted += 1;
            } else {
                let err = result.expect_err(&format!("{name} {mode}"));
                use solana_instruction_error::InstructionError::{Custom, InvalidAccountData};
                use solana_transaction_error::TransactionError::InstructionError;
                assert!(
                    matches!(err.err, InstructionError(0, Custom(_) | InvalidAccountData)),
                    "{name} {mode} {:?}",
                    err.err
                );
                eprintln!("{name},{mode},{:?}", err.err);
                rejected += 1;
            }
            for (key, expected) in [(src, from), (dst, to), (mint, asset)] {
                let actual = vm.get_account(&key).unwrap();
                assert_eq!(actual.owner, token);
                assert_eq!(actual.data, expected, "{name} {mode} {key}");
            }
        };
        for (bps, cap) in [
            (0, 100),
            (1, 0),
            (1, 100),
            (25, 100),
            (325, 100),
            (9999, u64::MAX),
            (10000, u64::MAX),
        ] {
            for qty in [
                1, 2, 399, 400, 401, 9999, 10000, 10001, 39999, 40000, 40001, 1_000_000,
            ] {
                exercise("ok", qty, bps, cap);
            }
        }
        for mode in [
            "decimals",
            "wrong_mint",
            "wrong_authority",
            "frozen",
            "no_config",
            "missing_amount",
            "withheld_overflow",
            "balance_overflow",
        ] {
            exercise(mode, 401, 25, 100);
        }
        exercise("zero", 0, 25, 100);
        exercise("insufficient", 1_000_001, 25, 100);
        if custody {
            exercise("fee_mismatch", 401, 25, 100);
        }
        println!("{name},{accepted},{rejected}");
    }
}
