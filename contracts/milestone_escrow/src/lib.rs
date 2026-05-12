#![cfg_attr(not(feature = "std"), no_std, no_main)]

#[ink::contract]
mod milestone_escrow {
    /// Escrow status.
    #[derive(Clone, Copy, Debug, PartialEq, Eq)]
    #[cfg_attr(feature = "std", derive(ink::storage::traits::StorageLayout))]
    #[ink::scale_derive(Encode, Decode, TypeInfo)]
    pub enum Status {
        Active,
        Released,
        Refunded,
    }

    /// Contract-level errors.
    #[derive(Clone, Copy, Debug, PartialEq, Eq)]
    #[ink::scale_derive(Encode, Decode, TypeInfo)]
    pub enum Error {
        NotPayer,
        NotActive,
        NoDeposit,
        TransferFailed,
    }

    pub type Result<T> = core::result::Result<T, Error>;

    #[ink(event)]
    pub struct EscrowCreated {
        #[ink(topic)]
        payer: AccountId,
        #[ink(topic)]
        payee: AccountId,
        amount: Balance,
    }

    #[ink(event)]
    pub struct Released {
        #[ink(topic)]
        payer: AccountId,
        #[ink(topic)]
        payee: AccountId,
        amount: Balance,
    }

    #[ink(event)]
    pub struct Refunded {
        #[ink(topic)]
        payer: AccountId,
        amount: Balance,
    }

    #[ink(storage)]
    pub struct MilestoneEscrow {
        payer: AccountId,
        payee: AccountId,
        amount: Balance,
        status: Status,
    }

    impl MilestoneEscrow {
        /// Create an escrow and lock the transferred POT balance.
        #[ink(constructor, payable)]
        pub fn new(payee: AccountId) -> Result<Self> {
            let amount = Self::env().transferred_value();
            if amount == 0 {
                return Err(Error::NoDeposit);
            }

            let payer = Self::env().caller();
            Self::env().emit_event(EscrowCreated {
                payer,
                payee,
                amount,
            });

            Ok(Self {
                payer,
                payee,
                amount,
                status: Status::Active,
            })
        }

        /// Release the locked POT to the payee.
        #[ink(message)]
        pub fn release(&mut self) -> Result<()> {
            self.ensure_payer()?;
            self.ensure_active()?;

            self.env()
                .transfer(self.payee, self.amount)
                .map_err(|_| Error::TransferFailed)?;
            self.status = Status::Released;

            self.env().emit_event(Released {
                payer: self.payer,
                payee: self.payee,
                amount: self.amount,
            });
            Ok(())
        }

        /// Refund the locked POT to the payer.
        #[ink(message)]
        pub fn refund(&mut self) -> Result<()> {
            self.ensure_payer()?;
            self.ensure_active()?;

            self.env()
                .transfer(self.payer, self.amount)
                .map_err(|_| Error::TransferFailed)?;
            self.status = Status::Refunded;

            self.env().emit_event(Refunded {
                payer: self.payer,
                amount: self.amount,
            });
            Ok(())
        }

        /// Return the escrow's immutable participants and mutable status.
        #[ink(message)]
        pub fn get_escrow(&self) -> (AccountId, AccountId, Balance, Status) {
            (self.payer, self.payee, self.amount, self.status)
        }

        #[ink(message)]
        pub fn payer(&self) -> AccountId {
            self.payer
        }

        #[ink(message)]
        pub fn payee(&self) -> AccountId {
            self.payee
        }

        #[ink(message)]
        pub fn amount(&self) -> Balance {
            self.amount
        }

        #[ink(message)]
        pub fn status(&self) -> Status {
            self.status
        }

        fn ensure_payer(&self) -> Result<()> {
            if self.env().caller() != self.payer {
                return Err(Error::NotPayer);
            }
            Ok(())
        }

        fn ensure_active(&self) -> Result<()> {
            if self.status != Status::Active {
                return Err(Error::NotActive);
            }
            Ok(())
        }
    }

    #[cfg(test)]
    mod tests {
        use super::*;
        use ink::env::test;

        fn accounts() -> test::DefaultAccounts<ink::env::DefaultEnvironment> {
            test::default_accounts::<ink::env::DefaultEnvironment>()
        }

        fn set_caller(caller: AccountId, value: Balance) {
            test::set_caller::<ink::env::DefaultEnvironment>(caller);
            test::set_value_transferred::<ink::env::DefaultEnvironment>(value);
        }

        #[ink::test]
        fn creates_escrow_with_deposit() {
            let accounts = accounts();
            set_caller(accounts.alice, 10);

            let escrow = MilestoneEscrow::new(accounts.bob).expect("escrow");

            assert_eq!(
                escrow.get_escrow(),
                (accounts.alice, accounts.bob, 10, Status::Active)
            );
        }

        #[ink::test]
        fn rejects_zero_deposit() {
            let accounts = accounts();
            set_caller(accounts.alice, 0);

            assert!(matches!(
                MilestoneEscrow::new(accounts.bob),
                Err(Error::NoDeposit)
            ));
        }

        #[ink::test]
        fn only_payer_can_release_or_refund() {
            let accounts = accounts();
            set_caller(accounts.alice, 10);
            let mut escrow = MilestoneEscrow::new(accounts.bob).expect("escrow");

            test::set_caller::<ink::env::DefaultEnvironment>(accounts.charlie);

            assert_eq!(escrow.release(), Err(Error::NotPayer));
            assert_eq!(escrow.refund(), Err(Error::NotPayer));
        }
    }
}
