# 1. Import the special tool we just installed
import imdlib as imd

# 2. Define the years and variables we want.
# We will get data from the year 2000 to 2024.
start_year = 2000
end_year = 2024

# --- First, let's get the Maximum Temperature data ---

print("Starting download for Maximum Temperature (tmax)...")

# 3. This is the magic line. It tells the tool to get the 'tmax' data for our years.
# It will download the difficult.GRD files for you.
temp_data = imd.get_data('tmax', start_year, end_year, fn_format='yearwise')
print("...Temperature download successful!")

# 4. This line converts the difficult data into a modern, easy-to-use format.
temp_dataset = temp_data.get_xarray()

# 5. This line saves our clean temperature data into a single.nc file.
temp_output_filename = f"temperature_max_{start_year}_{end_year}.nc"
temp_dataset.to_netcdf(temp_output_filename)
print(f"Successfully saved clean temperature data to: {temp_output_filename}\n")


# --- Second, let's get the Rainfall data ---

print("Starting download for Rainfall (rain)...")

# 6. We do the exact same thing, but this time for 'rain'.
rain_data = imd.get_data('rain', start_year, end_year, fn_format='yearwise')
print("...Rainfall download successful!")

# 7. Convert the rainfall data.
rain_dataset = rain_data.get_xarray()

# 8. Save the clean rainfall data into its own.nc file.
rain_output_filename = f"rainfall_{start_year}_{end_year}.nc"
rain_dataset.to_netcdf(rain_output_filename)
print(f"Successfully saved clean rainfall data to: {rain_output_filename}\n")

print("All weather data has been downloaded and saved successfully!")