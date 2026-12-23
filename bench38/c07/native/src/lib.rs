// Local fixture programs. The two backends share guards and arithmetic only.
#![allow(unexpected_cfgs)]
#[cfg(feature = "rust")]
mod backend {
    pub use solana_account_info::AccountInfo;
    use solana_instruction::{AccountMeta, Instruction};
    pub use solana_program_error::ProgramError;
    pub use solana_pubkey::Pubkey;
    pub fn key(a: &AccountInfo) -> [u8; 32] {
        a.key.to_bytes()
    }
    pub fn owner(a: &AccountInfo) -> [u8; 32] {
        a.owner.to_bytes()
    }
    pub fn writable(a: &AccountInfo) -> bool {
        a.is_writable
    }
    pub fn executable(a: &AccountInfo) -> bool {
        a.executable
    }
    pub fn signer(a: &AccountInfo) -> bool {
        a.is_signer
    }
    pub fn derive(p: &Pubkey, user: &[u8]) -> ([u8; 32], u8) {
        let (addr, b) = Pubkey::find_program_address(&[b"vault", user], p);
        (addr.to_bytes(), b)
    }
    pub fn call<const N: usize>(
        program: &AccountInfo,
        accounts: [&AccountInfo; N],
        data: &[u8],
        seeds: Option<(&[u8], u8)>,
    ) -> Result<(), ProgramError> {
        let metas = accounts
            .iter()
            .enumerate()
            .map(|(i, a)| AccountMeta {
                pubkey: *a.key,
                is_writable: i == 0 || i == N - 2,
                is_signer: i == N - 1,
            })
            .collect();
        let ix = Instruction {
            program_id: *program.key,
            accounts: metas,
            data: data.to_vec(),
        };
        let infos = accounts.map(|a| a.clone());
        match seeds {
            Some((key, b)) => solana_cpi::invoke_signed(&ix, &infos, &[&[b"vault", key, &[b]]]),
            None => solana_cpi::invoke(&ix, &infos),
        }
    }
}
#[cfg(feature = "pinocchio")]
mod backend {
    pub use pinocchio::{account_info::AccountInfo, program_error::ProgramError, pubkey::Pubkey};
    use pinocchio::{
        instruction::{AccountMeta, Instruction, Seed, Signer},
        program,
    };
    pub fn key(a: &AccountInfo) -> [u8; 32] {
        *a.key()
    }
    pub fn owner(a: &AccountInfo) -> [u8; 32] {
        *a.owner()
    }
    pub fn writable(a: &AccountInfo) -> bool {
        a.is_writable()
    }
    pub fn executable(a: &AccountInfo) -> bool {
        a.executable()
    }
    pub fn signer(a: &AccountInfo) -> bool {
        a.is_signer()
    }
    pub fn derive(p: &Pubkey, user: &[u8]) -> ([u8; 32], u8) {
        pinocchio::pubkey::find_program_address(&[b"vault", user], p)
    }
    pub fn call<const N: usize>(
        p: &AccountInfo,
        accounts: [&AccountInfo; N],
        data: &[u8],
        seeds: Option<(&[u8], u8)>,
    ) -> Result<(), ProgramError> {
        let metas: [AccountMeta; N] = core::array::from_fn(|i| {
            AccountMeta::new(accounts[i].key(), i == 0 || i == N - 2, i == N - 1)
        });
        let ix = Instruction {
            program_id: p.key(),
            accounts: &metas,
            data,
        };
        if let Some((key, b)) = seeds {
            let bump = [b];
            let list = [Seed::from(b"vault"), Seed::from(key), Seed::from(&bump)];
            program::invoke_signed(&ix, &accounts, &[Signer::from(&list)])
        } else {
            program::invoke(&ix, &accounts)
        }
    }
}
use backend::*;
#[cfg(feature = "rust")]
solana_program_entrypoint::entrypoint!(process);
#[cfg(feature = "pinocchio")]
pinocchio::entrypoint!(process, 8);

macro_rules! guard {
    ($x:expr) => {
        if !($x) {
            return Err(ProgramError::InvalidAccountData);
        }
    };
}
fn word(x: &[u8], off: usize) -> u64 {
    u64::from_le_bytes(x[off..off + 8].try_into().unwrap())
}
fn short(x: &[u8], off: usize) -> u64 {
    u16::from_le_bytes([x[off], x[off + 1]]) as u64
}
const CLASSIC: [u8; 32] = [
    6, 221, 246, 225, 215, 101, 161, 147, 217, 203, 225, 70, 206, 235, 121, 172, 28, 180, 133, 237,
    95, 91, 55, 145, 58, 140, 245, 133, 126, 255, 0, 169,
];
const MODERN: [u8; 32] = [
    6, 221, 246, 225, 238, 117, 143, 222, 24, 66, 93, 188, 228, 108, 205, 218, 182, 26, 252, 77,
    131, 185, 13, 39, 254, 189, 249, 40, 216, 161, 139, 252,
];
const CLOCK_ID: [u8; 32] = [
    6, 167, 213, 23, 24, 199, 116, 201, 40, 86, 99, 152, 105, 29, 94, 182, 139, 94, 184, 163, 155,
    75, 109, 92, 115, 85, 91, 33, 0, 0, 0, 0,
];
const SYSVAR: [u8; 32] = [
    6, 167, 213, 23, 24, 117, 247, 41, 199, 61, 147, 64, 143, 33, 97, 32, 6, 126, 216, 140, 118,
    224, 140, 40, 127, 193, 148, 96, 0, 0, 0, 0,
];
const MARKET: bool = cfg!(any(
    feature = "swap",
    feature = "stake",
    feature = "repay",
    feature = "fill"
));
const PDA: bool = !cfg!(feature = "epoch_fee");
fn process(pid: &Pubkey, a: &[AccountInfo], ix: &[u8]) -> Result<(), ProgramError> {
    guard!(a.len() == if MARKET { 7 } else { 6 });
    guard!(
        ix.len()
            == if MARKET {
                24
            } else if PDA {
                17
            } else {
                9
            }
    );
    let p = &a[a.len() - 1];
    let user = key(&a[0]);
    guard!(signer(&a[0]) && executable(p) && key(p) == if MARKET { CLASSIC } else { MODERN });
    let seeds = if PDA {
        let (expected, bump) = derive(pid, &user);
        guard!(key(&a[1]) == expected);
        Some((&user[..], bump))
    } else {
        None
    };
    let m = if PDA { 2 } else { 1 };
    for account in if MARKET { &a[2..6] } else { &a[m + 1..m + 3] } {
        guard!(writable(account) && owner(account) == key(p));
        let d = account.try_borrow_data()?;
        guard!(d.len() == if MARKET { 165 } else { 178 });
        guard!(d[108] == 1);
        if !MARKET {
            guard!(d[165] == 2 && short(&d, 166) == 2 && short(&d, 168) == 8);
        }
    }
    if MARKET {
        guard!(word(ix, 0) == 1 && writable(&a[1]) && &owner(&a[1])[..] == pid.as_ref() as &[u8]);
        let n = word(ix, 8);
        let q = {
            let mut state = a[1].try_borrow_mut_data()?;
            guard!(state.len() == 112 && word(&state, 0) == 43 && state[8..40] == user);
            guard!(state[48..80] == key(&a[2]) && state[80..112] == key(&a[4]));
            let x = a[2].try_borrow_data()?;
            let e = a[3].try_borrow_data()?;
            let y = a[4].try_borrow_data()?;
            let f = a[5].try_borrow_data()?;
            guard!(x[32..64] == key(&a[1]) && y[32..64] == key(&a[1]));
            guard!(e[32..64] == user && f[32..64] == user);
            guard!(x[..32] == e[..32] && y[..32] == f[..32] && x[..32] != y[..32]);
            let (v, x, y) = (word(&state, 40), word(&x, 64), word(&y, 64));
            for t in [v, x, y, n] {
                guard!((1..=1000000).contains(&t));
            }
            let (q, next) = if cfg!(feature = "swap") {
                (y * (997 * n) / (1000 * x + 997 * n), v + n * 3 / 1000)
            } else if cfg!(feature = "stake") {
                let q = n * v / x;
                (q, v + q)
            } else if cfg!(feature = "repay") {
                guard!(n <= v);
                (n * y / v, v - n)
            } else {
                guard!(n % 10 == 0 && n / 10 <= v);
                (n / 10, v - n / 10)
            };
            guard!(q != 0 && q >= word(ix, 16) && q <= y && word(&f, 64).checked_add(q).is_some());
            state[40..48].copy_from_slice(&next.to_le_bytes());
            q
        };
        let mut transfer = [3u8; 9];
        transfer[1..].copy_from_slice(&n.to_le_bytes());
        call(p, [&a[3], &a[2], &a[0]], &transfer, None)?;
        transfer[1..].copy_from_slice(&q.to_le_bytes());
        call(p, [&a[4], &a[5], &a[1]], &transfer, seeds)
    } else {
        let n = word(ix, 0);
        guard!(n > 0 && owner(&a[m]) == MODERN);
        let fee = {
            let mint = a[m].try_borrow_data()?;
            guard!(
                mint.len() == 278
                    && mint[45] == 1
                    && mint[165] == 1
                    && short(&mint, 166) == 1
                    && short(&mint, 168) == 108
            );
            let src = a[m + 1].try_borrow_data()?;
            let dst = a[m + 2].try_borrow_data()?;
            guard!(
                src[..32] == key(&a[m]) && dst[..32] == key(&a[m]) && src[32..64] == key(&a[m - 1])
            );
            if PDA {
                word(ix, 9)
            } else {
                let clock = a[4].try_borrow_data()?;
                guard!(key(&a[4]) == CLOCK_ID && owner(&a[4]) == SYSVAR && clock.len() == 40);
                let off = if word(&clock, 16) >= word(&mint, 260) {
                    260
                } else {
                    242
                };
                let bps = short(&mint, off + 16);
                guard!(bps <= 10000);
                (n / 10000 * bps + (n % 10000 * bps + 9999) / 10000).min(word(&mint, off + 8))
            }
        };
        guard!(fee <= n);
        let mut transfer = [0; 19];
        transfer[..2].copy_from_slice(&[26, 1]);
        transfer[2..11].copy_from_slice(&ix[..9]);
        transfer[11..].copy_from_slice(&fee.to_le_bytes());
        call(
            p,
            [&a[m + 1], &a[m], &a[m + 2], &a[m - 1]],
            &transfer,
            seeds,
        )
    }
}
