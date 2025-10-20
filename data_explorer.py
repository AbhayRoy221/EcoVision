import xarray as xr
import pandas as pd

# Define the path to your data file
rainfall_file = 'data_download/rainfall_2000_2024.nc'

def explore_netcdf_data(filepath):
    """Opens a NetCDF file and prints its structure and sample data."""
    try:
        # Open the dataset using xarray
        ds = xr.open_dataset(filepath)

        # --- 1. Explore the data structure ---
        print("--- Dataset Structure ---")
        print(ds)
        print("\n--- Variables in this file ---")
        print(list(ds.data_vars))
        
        # --- 2. Select data for the Mula-Mutha river in Pune ---
        variable_name = 'rain'
        mula_mutha_lat = 18.53
        mula_mutha_lon = 73.84

        print(f"\n--- Extracting data for {variable_name} at Mula-Mutha River (Lat={mula_mutha_lat}, Lon={mula_mutha_lon}) ---")

        # --- FIX: Changed 'latitude' to 'lat' and 'longitude' to 'lon' to match your file's dimensions ---
        timeseries_data = ds[variable_name].sel(lat=mula_mutha_lat, lon=mula_mutha_lon, method='nearest')
        
        # --- 3. Convert to a Pandas Series for easy viewing ---
        df = timeseries_data.to_dataframe()

        print("\n--- Sample of Extracted Time Series Data (first 10 entries) ---")
        print(df.head(10))

    except FileNotFoundError:
        print(f"Error: The file was not found at {filepath}")
    except KeyError as e:
        print(f"Error: Could not find the variable {e}. Check the variable list above and update 'variable_name'.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")


# Run the exploration function
if __name__ == "__main__":
    explore_netcdf_data(rainfall_file)