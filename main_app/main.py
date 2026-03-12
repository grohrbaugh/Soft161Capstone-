from kivy.app import App
from kivy.modules import inspector
from kivy.core.window import Window
from kivy.properties import StringProperty
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.lang import Builder
from kivy.clock import Clock
from installer.database import create_user, get_session, create_database_if_not_exists, User, PortfolioEntry, Coin
from portfolio_tracker_app.portfoliomain import CryptoScreen, DeleteCScreen, UpdateCScreen, UpdatePScreen, \
    DeletePScreen, PortfolioScreen, ValueScreen, ViewCoinScreen
from historical_price_viewer_app.historicaltracker import (
    HistoricalMainScreen,
    SelectCoinScreen,
    ViewHistoryScreen
)

Builder.load_file('main_screen.kv')
Builder.load_file('../historical_price_viewer_app/historicaltracker.kv')
Builder.load_file('../portfolio_tracker_app/portfolio.kv')


class RootWidget(ScreenManager): pass


class HelpAppScreen(Screen): pass


class HomeScreen(Screen): pass


class CreateScreen(Screen): pass


class PortfolioHomeScreen(Screen): pass


class DeleteScreen(Screen): pass


class CryptoAppScreen(Screen):
    def on_pre_enter(self):
        self.ids.username_label.text = App.get_running_app().displayed_username


class LoginScreen(Screen):
    def on_pre_enter(self):
        from installer.database import get_session, User
        session = get_session()
        users = session.query(User).all()
        usernames = [u.user_name for u in users]
        self.ids.user_spinner.values = usernames
        self.ids.user_spinner.text = 'Choose User'


class Main(App):
    session = None
    selected_entry = None
    displayed_username = StringProperty('')

    def create_user(self, username):
        username = username.strip()
        root = self.root.get_screen('Create')
        create_label = root.ids.create_label

        if not username:
            create_label.text = "Username cannot be empty."
            Clock.schedule_once(lambda dt: self.clear_label(create_label), 5)
            return

        session = get_session()
        existing = session.query(User).filter_by(user_name=username).first()

        if existing:
            create_label.text = f"'{username}' already exists. Try again."
            Clock.schedule_once(lambda dt: self.clear_label(create_label), 5)
        else:
            create_user(username)
            self.displayed_username = username
            create_label.text = "Created"
            Clock.schedule_once(lambda dt: self.clear_label(create_label), 5)
            root.ids.new_user_name.text = ""
            self.root.current = 'CryptoApp'
            print(f"Usernames in DB: {[u.user_name for u in session.query(User).all()]}")

    def delete_user(self, username):
        username = username.strip()
        root = self.root.get_screen('Delete')
        delete_label = root.ids.delete_label

        if not username:
            delete_label.text = "Username cannot be empty."
            Clock.schedule_once(lambda dt: self.clear_label(delete_label), 5)
            return

        session = get_session()
        existing = session.query(User).filter_by(user_name=username).first()

        if not existing:
            delete_label.text = f"'{username}' already does not exist. Try again."
            Clock.schedule_once(lambda dt: self.clear_label(delete_label), 5)
        else:
            session.query(PortfolioEntry).filter_by(user_id=existing.user_id).delete()
            session.delete(existing)
            session.commit()
            delete_label.text = "Deleted"
            Clock.schedule_once(lambda dt: self.clear_label(delete_label), 5)
            print(f"Usernames in DB: {[u.user_name for u in session.query(User).all()]}")

    def get_portfolio_entries(self):
        session = get_session()
        user = session.query(User).filter_by(user_name=self.displayed_username).first()
        if not user:
            return []

        entries = (session.query(PortfolioEntry).filter_by(user_id=user.user_id).join(Coin).all())

        return [
            {
                'crypto': entry.coin.name,
                'amount': entry.quantity,
                'date': entry.purchase_date
            }
            for entry in entries
        ]

    def clear_label(self, label):
        label.text = ""

    def view_history_from_entry(self, entry):
        self.selected_entry = entry
        self.root.current = 'view_history'

    def build(self):
        inspector.create_inspector(Window, self)
        root = RootWidget()
        root.add_widget(HomeScreen(name='Home'))
        root.add_widget(DeleteScreen(name='Delete'))
        root.add_widget(LoginScreen(name='Login'))
        root.add_widget(CreateScreen(name='Create'))
        root.add_widget(CryptoAppScreen(name='CryptoApp'))
        root.add_widget(HelpAppScreen(name='Help'))
        root.current = 'Home'
        return root


if __name__ == '__main__':
    create_database_if_not_exists()
    Main.session = get_session()
    app = Main()
    app.run()
