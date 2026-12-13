import pandas as pd
from gridstatus import Ercot

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

fuel_mix = Ercot().get_fuel_mix("today")
print(fuel_mix.shape)
print(fuel_mix.columns.tolist())
print(fuel_mix.tail())
