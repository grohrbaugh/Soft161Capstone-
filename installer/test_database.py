from unittest import TestCase
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from installer.database import create_user, DB_URL, User, delete_user, PortfolioEntry, Coin
from installer.database import create_database_if_not_exists
create_database_if_not_exists()

class DB(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(DB_URL)
        cls.Session = sessionmaker(bind=cls.engine)

    def setUp(self):
            self.session = self.Session()

    def test_user_exists(self):
        create_user("TEST_NAME")
        user = self.session.query(User).filter_by(user_name="TEST_NAME").first()
        self.assertIsNotNone(user, "User TEST_NAME should exist in the database.")
        self.assertEqual(user.user_name, "TEST_NAME")
        delete_user(user.user_name)

    def test_portfolio_entry_creation(self):
        create_user("PORTFOLIO_TEST_USER")
        user = self.session.query(User).filter_by(user_name="PORTFOLIO_TEST_USER").first()

        coin = Coin(name="TestCoin", symbol="TST")
        self.session.add(coin)
        self.session.commit()

        entry = PortfolioEntry(
            user_id=user.user_id,
            coin_id=coin.coin_id,
            quantity=10.0,
            purchase_date="05/01/2025",
            purchase_price=250.00
        )
        self.session.add(entry)
        self.session.commit()

        fetched = self.session.query(PortfolioEntry).filter_by(user_id=user.user_id, coin_id=coin.coin_id).first()
        self.assertIsNotNone(fetched, "Portfolio entry should exist after creation.")
        self.assertEqual(fetched.quantity, 10.0)
        self.assertEqual(fetched.purchase_date, "05/01/2025")
        self.assertEqual(fetched.purchase_price, 250.00)

        self.session.delete(fetched)
        self.session.delete(coin)
        delete_user(user.user_name)
        self.session.commit()

    

    def test_delete_portfolio_entry(self):
        create_user("DELETE_TEST_USER")
        user = self.session.query(User).filter_by(user_name="DELETE_TEST_USER").first()

        coin = Coin(name="DeleteCoin", symbol="DEL")
        self.session.add(coin)
        self.session.commit()

        entry = PortfolioEntry(
            user_id=user.user_id,
            coin_id=coin.coin_id,
            quantity=3.0,
            purchase_date="05/04/2025",
            purchase_price=50.0
        )
        self.session.add(entry)
        self.session.commit()

        self.session.delete(entry)
        self.session.commit()

        result = self.session.query(PortfolioEntry).filter_by(entry_id=entry.entry_id).first()
        self.assertIsNone(result)

        self.session.delete(coin)
        delete_user(user.user_name)
        self.session.commit()




