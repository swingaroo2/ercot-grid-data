from gridstatus import Ercot

iso = Ercot()
fuel_mix = iso.get_fuel_mix("today")
print(fuel_mix.head())
