from sqlalchemy import create_engine, Column, Integer, String, Float, ForeignKey, text, inspect
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

Base = declarative_base()

#tables
class Coin(Base):
    __tablename__ = 'coin'
    coin_id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    symbol = Column(String(20), nullable=False)

class User(Base):
    __tablename__ = 'User'
    user_id = Column(Integer, primary_key=True)
    user_name = Column(String(100), nullable=False)



class PortfolioEntry(Base):
    __tablename__ = 'portfolio_entries'
    entry_id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('User.user_id'), nullable=False)
    coin_id = Column(Integer, ForeignKey('coin.coin_id'), nullable=False)
    quantity = Column(Float, nullable=False)
    purchase_date = Column(String(20), nullable=False)

    user = relationship('User')
    coin = relationship('Coin')

# connection settings
ROOT_URL = 'mysql+mysqlconnector://root:pass@localhost:3306'
DB_NAME = 'coin'
DB_URL = f'{ROOT_URL}/{DB_NAME}?charset=utf8mb4'

Session = None

def create_user(username):
    try:
        root_engine = create_engine(ROOT_URL, echo=True)
        with root_engine.begin() as conn:
            conn.execute(
                text("INSERT INTO coin.User (user_name) VALUES (:username)"),
                {'username': username}
            )
        print(f"User '{username}' created successfully.")
    except SQLAlchemyError as e:
        print("Error creating user:", e)

def get_session():
    global Session
    if Session is None:
        raise Exception("Database not initialized yet")
    return Session()

def delete_user(username):
    session = get_session()
    existing = session.query(User).filter_by(user_name=username).first()
    if existing:
        session.query(PortfolioEntry).filter_by(user_id=existing.user_id).delete()
        session.delete(existing)
        session.commit()

def create_database_if_not_exists():
    global Session

    root_engine = create_engine(ROOT_URL, echo=True)
    insp = inspect(root_engine)

    with root_engine.connect() as conn:
        result = conn.execute(text("SHOW DATABASES LIKE 'coin'"))
        exists = result.fetchone()

        if not exists:
            print("[Installer] Database 'coin' not found. Creating...")
            conn.execute(text(f"CREATE DATABASE {DB_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci"))
            conn.commit()

            engine = create_engine(DB_URL, echo=True)
            Base.metadata.create_all(engine)

            # Insert sample data
            session = sessionmaker(bind=engine)()
            sample = [
                {'user_name': 'user 1'},
                {'user_name': 'user 2'},
            ]
            for item in sample:
                if 'user_name' in item:
                    session.add(User(user_name=item['user_name']))
                else:
                    c = Coin(name=item['name'], symbol=item['symbol'])
                    session.add(c)
                    session.flush()

            session.commit()

        else:
            engine = create_engine(DB_URL, echo=True)
            Base.metadata.create_all(engine)

    Session = sessionmaker(bind=engine)

if __name__ == '__main__':
    create_database_if_not_exists()
