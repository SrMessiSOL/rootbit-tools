// Each row is a fresh, unsigned LiteSVM transaction with nonzero prior state.
use litesvm::LiteSVM;
use solana_account::Account;
use solana_address::Address;
use solana_instruction::{Instruction,AccountMeta};
use solana_transaction::Transaction;
use solana_transaction_error::TransactionError;
use solana_instruction_error::InstructionError;
use std::io::{self,BufRead};

fn main(){
    let [payer,vault,pid]=[31,32,33].map(|n|Address::from([n;32]));
    let mut base=LiteSVM::new().with_sigverify(false);
    base.add_program(pid,&std::fs::read(std::env::args().nth(1).unwrap()).unwrap()).unwrap();
    base.set_account(payer,Account{lamports:10_000_000,..Default::default()}).unwrap();
    base.set_account(vault,Account{owner:pid,lamports:10_000_000,data:vec![0xa5;48],..Default::default()}).unwrap();
    for row in io::stdin().lock().lines(){
        let data:Vec<u8>=row.unwrap().split_whitespace().flat_map(|n|n.parse::<u64>().unwrap().to_le_bytes()).collect();
        assert_eq!(data.len(),80);
        let mut vm=base.clone();
        let ix=Instruction{program_id:pid,data,accounts:vec![AccountMeta::new(vault,false)]};
        let mut tx=Transaction::new_with_payer(&[ix],Some(&payer));
        tx.message.recent_blockhash=vm.latest_blockhash();
        let status=match vm.send_transaction(tx){
            Ok(meta)=>{if std::env::args().nth(2).as_deref()==Some("--cu"){print!("{} ",meta.compute_units_consumed);} 0},
            Err(e)=>{assert_eq!(e.err,TransactionError::InstructionError(0,InstructionError::Custom(1)));1}
        };
        let a=vm.get_account(&vault).unwrap();
        assert_eq!((a.owner,a.lamports,a.data.len()),(pid,10_000_000,48));
        print!("{status}");
        for word in a.data.chunks_exact(8){print!(" {}",u64::from_le_bytes(word.try_into().unwrap()));}
        println!();
    }
}
