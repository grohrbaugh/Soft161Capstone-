from kivy.app import App
from kivy.uix.screenmanager import Screen
from pycoingecko import CoinGeckoAPI
from kivy.uix.screenmanager import ScreenManager
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
import mplfinance as mpf

cg = CoinGeckoAPI()

def fetch_top_100_coins(cg):
    return cg.get_coins_markets(
        vs_currency='usd',
        order='market_cap_desc',
        per_page=100,
        page=1,
        sparkline=False
    )

class HistoricalMainScreen(Screen):
    pass

class SelectCoinScreen(Screen):
    def on_enter(self):
        self.coin_data = fetch_top_100_coins(cg)
        coin_names = [coin['name'] for coin in self.coin_data]
        self.ids.coin_spinner.values = coin_names

    def update_coin_info(self, spinner, text):
        selected_coin = next((coin for coin in self.coin_data if coin['name'] == text), None)
        if selected_coin:
            self.ids.name_label.text = selected_coin['name']
            self.ids.symbol_image.source = selected_coin['image']
            self.ids.price_label.text = f"Current Price: ${selected_coin['current_price']:,.2f}"
            self.ids.change_label.text = f"24 Hour % Change: {selected_coin['price_change_percentage_24h']:.2f}%"

class ViewHistoryScreen(Screen):
    def on_enter(self):
        self.coin_data = fetch_top_100_coins(cg)
        coin_names = [coin['name'] for coin in self.coin_data]
        self.ids.coin_spinner.values = coin_names

        self.coin_lookup = {coin['name']: coin['id'] for coin in self.coin_data}

        app = App.get_running_app()
        entry = app.selected_entry

        if entry:
            coin_name = entry['crypto']
            purchase_date = entry['date']

            coin_id = self.coin_lookup.get(coin_name)
            if coin_id:
                self.view_chart_from_entry(coin_id, purchase_date)
            else:
                print(f"Coin ID for {coin_name} not found.")

    def plot_chart(self, coin_id, start_date, end_date, chart_type): # using mplfinanace for candlestick, matplotlib for line/bar
        from_timestamp = int(start_date.timestamp())
        to_timestamp = int(end_date.timestamp())

        data = cg.get_coin_market_chart_range_by_id(id=coin_id, vs_currency='usd', from_timestamp=from_timestamp, to_timestamp=to_timestamp)

        dataframe = pd.DataFrame(data['prices'], columns=['timestamp', 'price'])
        dataframe = dataframe.dropna(subset=['price'])
        dataframe['date'] = pd.to_datetime(dataframe['timestamp'], unit='ms')
        dataframe.set_index('date', inplace=True)

        price_summary = dataframe['price'].resample('1D').ohlc().dropna() # the 1D is to get data from 1 day of the cryptocurrency
        self.last_summary = price_summary
        self.last_coin_id = coin_id

        avg = price_summary['close'].mean()
        high = price_summary['high'].max()
        low = price_summary['low'].min()

        self.ids.avg_label.text = f"Average: ${avg:.6f}"
        self.ids.high_label.text = f"High: ${high:.6f}"
        self.ids.low_label.text = f"Low: ${low:.6f}"

        if chart_type == 'Candlestick':
            mpf.plot(price_summary, type='candle', style='charles', savefig='chart.png')
        elif chart_type == 'Bar':
            plt.figure(figsize=(10, 4))
            plt.bar(price_summary.index, price_summary['close'], color='purple')
            plt.title(chart_type)
            plt.xticks(rotation=45)
            plt.tight_layout()
            plt.savefig('chart.png')
            plt.close()
        else: # line chart
            plt.figure(figsize=(10, 4))
            price_summary['close'].plot(title='Line Chart', color='blue')
            plt.tight_layout()
            plt.savefig('chart.png')
            plt.close()

        self.ids.chart_image.source = 'chart.png'
        self.ids.chart_image.reload()

    def validate_dates(self):
        start = self.ids.start_date.text
        end = self.ids.end_date.text
        button = self.ids.view_chart_button

        try:
            start_date = datetime.strptime(start, '%m/%d/%Y')
            end_date = datetime.strptime(end, '%m/%d/%Y')
        except:
            button.text = 'Invalid date format'
            return False

        if end_date < start_date:
            button.text = 'End before start'
            return False

        if (end_date - start_date).days > 90: #updated 30 day range to 90
            button.text = 'Max 90-day range'
            return False

        coin_name = self.ids.coin_spinner.text
        chart_type = self.ids.chart_type_spinner.text

        coin_id = self.coin_lookup.get(coin_name)
        if not coin_id:
            button.text = 'Invalid coin'
            return False

        self.plot_chart(coin_id, start_date, end_date, chart_type)

        button.text = 'Chart Ready.'
        return True

    def view_chart_from_entry(self, coin_id, purchase_date):
        from datetime import datetime
        from_timestamp = int(datetime.strptime(purchase_date, '%m/%d/%Y').timestamp())
        to_timestamp = int(datetime.now().timestamp())

        data = cg.get_coin_market_chart_range_by_id(
            id=coin_id,
            vs_currency='usd',
            from_timestamp=from_timestamp,
            to_timestamp=to_timestamp
        )

        df = pd.DataFrame(data['prices'], columns=['timestamp', 'price'])
        df['date'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('date', inplace=True)

        plt.figure(figsize=(10, 4))
        df['price'].plot(title=f'Price Since {purchase_date}')
        plt.tight_layout()
        plt.savefig('chart.png')
        plt.close()

        self.ids.chart_image.source = 'chart.png'
        self.ids.chart_image.reload()

    def export_csv(self):
        if hasattr(self, 'last_summary') and hasattr(self, 'last_coin_id'):
            filename = f"{self.last_coin_id}_historical_data.csv"
            self.last_summary.to_csv(filename)
            print("Exported historical data}")
        else:
            print("No historical data to export")

class RootWidget(ScreenManager):
    pass

class HistoricalTrackerApp(App):
    selected_entry = None

    def build(self):
        return RootWidget()

class NewTransactionScreen(Screen):
    pass

if __name__ == '__main__':
    HistoricalTrackerApp().run()



