from datetime import datetime, timedelta
import pandas as pd
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.properties import StringProperty, NumericProperty
from matplotlib import pyplot as plt
from pycoingecko import CoinGeckoAPI
from installer.database import PortfolioEntry, Coin, get_session, User


class RootWidget(ScreenManager):
    pass


class portfolio(App):
    cg = CoinGeckoAPI()
    coin_list = cg.get_coins_list()
    coin_name_to_id = {coin['name'].lower(): coin['id'] for coin in coin_list}

    def build(self):
        return RootWidget()


class HomeScreen(Screen):
    pass


class CryptoScreen(Screen):
    new_crypto = StringProperty('')
    crypto_price = StringProperty('')
    crypto_symbol = StringProperty('')
    cg = CoinGeckoAPI()
    error = StringProperty('')

    def update_crypto_price(self):
        if self.new_crypto:
            price_data = self.cg.get_price(ids=self.new_crypto.lower(), vs_currencies='usd')
            coin_data = price_data.get(self.new_crypto.lower())
            if coin_data and 'usd' in coin_data:
                self.crypto_price = str(coin_data['usd'])
            else:
                self.crypto_price = 'Not Found'
        else:
            self.crypto_price = 'Not Found'

    def submit(self):
        app = App.get_running_app()
        crypto_name = self.ids.text1.text.strip()
        crypto_symbol = self.ids.text2.text.strip()
        session = get_session()
        if self.crypto_price == 'Not Found':
            self.error = 'Cryptocurrency Not Found'
        elif crypto_symbol == '':
            self.error = 'Please Enter they Cryptocurrency Symbol'
        elif session.query(Coin).filter_by(symbol=crypto_symbol).first():
            self.error = 'This Symbol Already Exists. Please Enter A Different One.'
        else:
            self.error = ''
            new_coin = Coin(name=crypto_name, symbol=crypto_symbol)
            session.add(new_coin)
            session.commit()
            self.error = 'Cryptocurrency successfully added.'


class UpdateCScreen(Screen):
    old_symbol = StringProperty('')
    new_symbol = StringProperty('')
    error = StringProperty('')

    def update_symbol(self):
        old_symbol = self.ids.old_symbol.text.strip()
        new_symbol = self.ids.new_symbol.text.strip()
        self.old_symbol = old_symbol
        self.new_symbol = new_symbol
        session = get_session()
        coin = session.query(Coin).filter_by(symbol=old_symbol).first()
        if not old_symbol:
            self.error = 'Please Enter the Symbol You Want Updated.'
        elif not new_symbol:
            self.error = 'Please Enter the Symbol You Want to Update to.'
        elif not coin:
            self.error = 'This Symbol Does Not Exist.'
        elif session.query(Coin).filter_by(symbol=new_symbol).first():
            self.error = 'New Symbol Already Exists.'
        else:
            coin.symbol = new_symbol
            session.commit()
            self.error = f'Symbol Updated Successfully from {old_symbol} to {new_symbol}.'


class DeleteCScreen(Screen):
    crypto_delete = StringProperty('')
    error = StringProperty('')

    def delete_crypto(self):
        crypto_delete = self.ids.delete_crypto.text.strip()
        self.crypto_delete = crypto_delete
        session = get_session()
        coin = session.query(Coin).filter_by(name=crypto_delete).first()

        if not crypto_delete:
            self.error = 'Please Enter Cryptocurrency To Delete.'
        elif not coin:
            self.error = 'This Cryptocurrency Was Not Found.'
        elif session.query(PortfolioEntry).filter_by(coin_id=coin.coin_id).first():
            self.error = 'You Have Portfolio Entries that Use this Cryptocurrency. Please Delete Them Before Removing the Currency.'
        else:
            session.delete(coin)
            session.commit()
            self.error = f'{crypto_delete} has been Deleted.'


class PortfolioScreen(Screen):
    crypto_entry = StringProperty('')
    error = StringProperty('')
    amount_purchased = NumericProperty(0.00)
    amount_purchased_text = StringProperty('')
    date_purchased = StringProperty('')

    def is_in_crypto_list(self, crypto):
        session = get_session()
        return session.query(Coin).filter_by(name=crypto).first() is not None

    def submit_portfolio(self):
        app = App.get_running_app()
        crypto_entry = self.ids.text3.text
        amount_purchased_text = self.ids.text4.text
        date_purchased = self.ids.text5.text
        self.crypto_entry = crypto_entry
        self.amount_purchased_text = amount_purchased_text
        self.date_purchased = date_purchased

        if crypto_entry == '':
            self.error = 'Please Enter Cryptocurrency'
        elif self.is_in_crypto_list(crypto_entry) == False:
            self.error = 'This cryptocurrency is not in your portfolio. Please enter a valid cryptocurrency, or add it on the "New Cryptocurrency" screen.'
        elif self.date_purchased == '':
            self.error = 'Please Enter Date Purchased'
        else:
            try:
                parsed_date = datetime.strptime(date_purchased, '%m/%d/%Y')
                max_days = 90
                if parsed_date < datetime.now() - timedelta(days=max_days):
                    self.error = f'Date must be within the past {max_days} days.'
                    return
            except ValueError:
                self.error = 'Date must be in MM/DD/YYYY format.'
                return

            try:
                self.amount_purchased = float(amount_purchased_text)
            except ValueError:
                self.error = 'Please enter a valid amount purchased.'
                return
            session = get_session()
            user = session.query(User).filter_by(user_name=app.displayed_username).first()
            if not user:
                self.error = 'User not found.'
                return

            coin = session.query(Coin).filter_by(name=crypto_entry).first()
            if not coin:
                self.error = 'Cryptocurrency not found in coin table.'
                return

            entry = PortfolioEntry(
                user_id=user.user_id,
                coin_id=coin.coin_id,
                quantity=self.amount_purchased,

                purchase_date=self.date_purchased
            )

            session.add(entry)
            session.commit()
            self.error = 'Portfolio entry added successfully.'


class UpdatePScreen(Screen):
    app = App.get_running_app()
    crypto_old = StringProperty('')
    crypto_new = StringProperty('')
    amount_old = NumericProperty(0)
    amount_new = NumericProperty(0)
    date_old = StringProperty('')
    date_new = StringProperty('')
    error = StringProperty('')
    matching_portfolio_found = False

    def update_entry(self):
        self.crypto_old = self.ids.old_crypto.text.strip()
        self.crypto_new = self.ids.new_crypto.text.strip()
        self.amount_old = self.ids.old_amount.text.strip()
        self.amount_new = self.ids.new_amount.text.strip()
        self.date_old = self.ids.old_date.text.strip()
        self.date_new = self.ids.new_date.text.strip()
        if not all([self.crypto_old, self.crypto_new, self.amount_old, self.amount_new, self.date_old, self.date_new]):
            self.error = 'All Fields Must Be Filled Out.'
            return

        session = get_session()
        user = session.query(User).filter_by(user_name=App.get_running_app().displayed_username).first()
        if not user:
            self.error = 'User not found.'
            return

        coin_old = session.query(Coin).filter_by(name=self.crypto_old).first()
        coin_new = session.query(Coin).filter_by(name=self.crypto_new).first()

        if not coin_old or not coin_new:
            self.error = 'One of the cryptocurrencies does not exist.'
            return

        entry = session.query(PortfolioEntry).filter_by(
            user_id=user.user_id,
            coin_id=coin_old.coin_id,
            quantity=float(self.amount_old),
            purchase_date=self.date_old
        ).first()

        if not entry:
            self.error = 'No Matching Portfolio Entry Found.'
            return

        entry.coin_id = coin_new.coin_id
        entry.quantity = float(self.amount_new)
        entry.purchase_date = self.date_new
        session.commit()
        self.error = 'Portfolio Entry Successfully Updated.'


class DeletePScreen(Screen):
    app = App.get_running_app()
    crypto_entry_delete = StringProperty('')
    amount_delete = NumericProperty(0)
    date_delete = StringProperty('')
    error = StringProperty('')
    matching_portfolio_found = False

    def delete_entry(self):
        self.crypto_entry_delete = self.ids.delete_crypto_entry.text.strip()
        self.amount_delete = self.ids.delete_amount.text.strip()
        self.date_delete = self.ids.delete_date.text.strip()

        if not all([self.crypto_entry_delete, self.amount_delete, self.date_delete]):
            self.error = 'All Fields Must Be Filled Out.'
            return

        session =  get_session()
        user = session.query(User).filter_by(user_name=App.get_running_app().displayed_username).first()
        if not user:
            self.error = 'User not found.'
            return

        coin = session.query(Coin).filter_by(name=self.crypto_entry_delete).first()
        if not coin:
            self.error = 'Cryptocurrency not found.'
            return

        entry = session.query(PortfolioEntry).filter_by(
            user_id=user.user_id,
            coin_id=coin.coin_id,
            quantity=float(self.amount_delete),
            purchase_date=self.date_delete
        ).first()

        if not entry:
            self.error = 'No Matching Portfolio Entry Found.'
            return

        session.delete(entry)
        session.commit()
        self.error = 'Portfolio Entry Successfully Deleted.'


class ValueScreen(Screen):
    old_portfolio_total = NumericProperty(0)
    new_portfolio_total = NumericProperty(0)
    percentage_change = NumericProperty(0)
    cg = CoinGeckoAPI()
    display_total = StringProperty('$0.00')
    display_change = StringProperty('0.00%')

    def calculate_total(self):
        app = App.get_running_app()
        session = get_session()
        self.new_portfolio_total = 0
        try:
            user = session.query(User).filter_by(user_name=app.displayed_username).first()
            if not user:
                self.error = 'User not found.'
                return

            entries = (
                session.query(PortfolioEntry, Coin)
                .join(Coin, Coin.coin_id == PortfolioEntry.coin_id)
                .filter(PortfolioEntry.user_id == user.user_id)
                .all()
            )

            for entry, coin in entries:
                price_data = self.cg.get_price(ids=coin.name.lower(), vs_currencies='usd')
                usd_price = price_data.get(coin.name.lower(), {}).get('usd', 0)
                self.new_portfolio_total += usd_price * float(entry.quantity)
        except Exception as e:
            print("Price fetch error:", e)
            self.new_portfolio_total = 0
        self.display_total = "${:.2f}".format(self.new_portfolio_total)
        return self.display_total

    def calculate_percentage_change(self):
        if self.old_portfolio_total == 0:
            self.percentage_change = 100
            self.display_change = '100.00%'
        else:
            self.percentage_change = ((
            self.new_portfolio_total - self.old_portfolio_total) / self.old_portfolio_total) * 100
            self.display_change = "{:.2f}%".format(self.percentage_change)
        self.old_portfolio_total = self.new_portfolio_total
        return self.display_change


class ViewCoinScreen(Screen):
    def on_enter(self):
        self.populate_portfolio()

    def open_history_screen(self, entry_pair):
        app = App.get_running_app()
        app.selected_entry = entry_pair
        app.root.current = 'view_history'

    def populate_portfolio(self):
        app = App.get_running_app()
        session = get_session()
        layout = self.ids.coin_list
        layout.clear_widgets()

        user = session.query(User).filter_by(user_name=app.displayed_username).first()
        if not user:
            return

        entries = (
            session.query(PortfolioEntry, Coin)
            .join(Coin, Coin.coin_id == PortfolioEntry.coin_id)
            .filter(PortfolioEntry.user_id == user.user_id)
            .all()
        )

        for entry, coin in entries:
            row = BoxLayout(orientation='horizontal', size_hint_y=None, height=40)

            info = f"{coin.name} | {entry.quantity} | {entry.purchase_date}"
            info_btn = Button(text=info, size_hint_x=0.7)

            view_btn = Button(text="View History", size_hint_x=0.3)
            entry_dict = {
                'crypto': coin.name,
                'amount': entry.quantity,
                'date': entry.purchase_date
            }
            view_btn.bind(on_press=lambda inst, e=entry_dict: app.view_history_from_entry(e))

            row.add_widget(info_btn)
            row.add_widget(view_btn)
            layout.add_widget(row)

    def plot_history(self, entry_pair):
        entry, coin = entry_pair
        coin_name = coin.name
        date_str = entry.purchase_date

        try:
            purchase_date = datetime.strptime(date_str, '%m/%d/%Y')
        except ValueError:
            print("Invalid date format in portfolio entry:", date_str)
            return

        if (datetime.now() - purchase_date).days > 90:
            purchase_date = datetime.now() - timedelta(days=90)
        coin_id = portfolio.coin_name_to_id.get(coin_name.lower())

        if not coin_id:
            print(f"Coin ID not found for: {coin_name}")
            return

        from_timestamp = int(purchase_date.timestamp())
        to_timestamp = int(datetime.now().timestamp())

        data = portfolio.cg.get_coin_market_chart_range_by_id(
            id=coin_id,
            vs_currency='usd',
            from_timestamp=from_timestamp,
            to_timestamp=to_timestamp
        )

        df = pd.DataFrame(data['prices'], columns=['timestamp', 'price'])
        df['date'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('date', inplace=True)

        plt.figure(figsize=(10, 4))
        df['price'].plot(title=f'{coin_name} price since {date_str}', color='green')
        plt.tight_layout()
        plt.savefig('chart.png')
        plt.close()

        self.ids.entry_chart_image.source = 'chart.png'
        self.ids.entry_chart_image.reload()


class PortfolioHomeScreen(Screen):
    pass


if __name__ == '__main__':
    app = portfolio()
    app.run()