import xarray as xr
import pandas as pd

# --- Configuration ---
INPUT_FILE = 'data_download/rainfall_2000_2024.nc'
OUTPUT_FILE = 'processed_yearly_rainfall.csv'
TARGET_LAT = 18.53
TARGET_LON = 73.84

def process_netcdf_to_yearly_csv():
    """
    Reads the daily NetCDF data, calculates total annual rainfall for a specific
    location, and saves it to a CSV file.
    """
    print(f"--- Starting data processing for {INPUT_FILE} ---")
    
    # 1. Open the dataset
    ds = xr.open_dataset(INPUT_FILE)

    # 2. Select the data for the specific coordinates
    location_data = ds['rain'].sel(lat=TARGET_LAT, lon=TARGET_LON, method='nearest')

    # 3. Resample the daily data to yearly totals. '1Y' stands for 1 Year.
    yearly_data = location_data.resample(time='1Y').sum()

    # 4. Convert to a pandas DataFrame for easier handling
    df = yearly_data.to_dataframe()

    # 5. Clean up the DataFrame
    df = df.reset_index() # Make the 'time' index a regular column
    df['year'] = df['time'].dt.year # Create a 'year' column
    df = df.rename(columns={'rain': 'total_rainfall_mm'}) # Rename for clarity
    
    # Keep only the essential columns
    final_df = df[['year', 'total_rainfall_mm']]

    # 6. Save the processed data to a new CSV file
    final_df.to_csv(OUTPUT_FILE, index=False)
    
    print(f"Processing complete. Data saved to {OUTPUT_FILE}")
    print("--- Sample of the processed data ---")
    print(final_df.head())

if __name__ == "__main__":
    process_netcdf_to_yearly_csv()

