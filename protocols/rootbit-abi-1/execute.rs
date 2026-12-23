// Offline native ABI execution oracle. No compiler or client imports.
use litesvm::LiteSVM;
use solana_account::Account;
use solana_address::Address;
use solana_instruction::{AccountMeta,Instruction};
use solana_transaction::Transaction;
use solana_transaction_error::TransactionError;
use solana_instruction_error::InstructionError;

fn main() {
    let elf=std::fs::read("vault.so").unwrap();
    let wire=std::fs::read("client.bin").unwrap();
    // (starting balance, amount, owner matches, expected status, final balance)
    let cases=[
        (100u64,25u64,true,0u32,75u64),
        (100,100,true,0,0),
        (u64::MAX,1<<63,true,0,(1<<63)-1),
        (100,0,true,18,100),
        (100,101,true,17,100),
        (100,25,false,16,100),
        (100,0,false,18,100),
        (0,1,false,16,0),
    ];
    assert_eq!(wire.len(),cases.len()*41);
    for (i,(balance,amount,valid,status,after)) in cases.into_iter().enumerate(){
        let mut vm=LiteSVM::new().with_sigverify(false);
        let [payer,authority,delegate,vault,mint,pid]=[31,32,33,34,35,36].map(|n|Address::from([n;32]));
        vm.add_program(pid,&elf).unwrap();
        let state=|v:u64| [v.to_le_bytes().as_slice(),&[99],&[7;32]].concat();
        for address in [payer,authority,delegate,vault,mint] {
            let mut a=Account{lamports:10_000_000,..Account::default()};
            if address==vault {a.owner=pid; a.data=state(balance);}
            vm.set_account(address,a).unwrap();
        }
        let data=wire[i*41..(i+1)*41].to_vec();
        assert_eq!(data,[amount.to_le_bytes().as_slice(),&[13],&[if valid{7}else{8};32]].concat());
        let ix=Instruction{program_id:pid,data,accounts:vec![AccountMeta::new(authority,true),
            AccountMeta::new_readonly(delegate,true),AccountMeta::new(vault,false),
            AccountMeta::new_readonly(mint,false)]};
        let mut tx=Transaction::new_with_payer(&[ix],Some(&payer));
        tx.message.recent_blockhash=vm.latest_blockhash();
        match vm.send_transaction(tx){
            Ok(_)=>assert_eq!(status,0),
            Err(f)=>{assert_ne!(status,0);assert_eq!(f.err,TransactionError::InstructionError(0,InstructionError::Custom(status)));}
        }
        let account=vm.get_account(&vault).unwrap();
        assert_eq!(account.data,state(after));
        assert_eq!(account.owner,pid);
        assert_eq!(account.lamports,10_000_000);
        println!("{i},{status},{after}");
    }
}
