        {
            use crate::epoch230_observe as obs;
            if self.slot() == obs::PRIOR || self.slot() == obs::PARENT {
                assert_eq!(self.cluster_type(), solana_sdk::genesis_config::ClusterType::MainnetBeta);
                let fork = self.hard_forks.read().unwrap().get_hash_data(self.slot(), self.parent_slot());
                let key = obs::TOKEN.parse::<solana_sdk::pubkey::Pubkey>().unwrap();
                let (account, modified) = self.get_account_modified_slot(&key).unwrap();
                let row = format!("{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\n",
                    self.slot(), self.parent_slot(), self.parent_hash, hash, accounts_delta_hash.hash,
                    self.signature_count(), self.last_blockhash(), self.capitalization(), fork.is_some(),
                    self.demote_sysvar_write_locks(), modified, account.lamports, account.executable,
                    account.rent_epoch, obs::nominal(&account, &key));
                obs::save(self.slot(), "bank", row.as_bytes());
            }
        }
