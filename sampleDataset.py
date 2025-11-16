import pandas as pd
import numpy as np

def sample_wind_locations(
    excel_path,
    criteria,
    output_csv='locations.csv',
    output_excel='locations_detailed.xlsx'
):
    """
    Sample wind farm locations based on flexible criteria.
    
    Parameters:
    -----------
    excel_path : str
        Path to the Global Wind Power Tracker Excel file
    criteria : list of dict
        Each dict can have:
        - 'region': continent name (e.g., 'Europe')
        - 'subregion': subregion name
        - 'country': country name (e.g., 'USA', 'Portugal')
        - 'n': number of samples to take
        - 'status': list of allowed statuses or None for all
        
        Hierarchy: country > subregion > region
        
    Example:
    criteria = [
        {'region': 'Europe', 'n': 500, 'status': ['operating']},
        {'country': 'USA', 'n': 100, 'status': None},
        {'subregion': 'Southeast Asia', 'n': 50, 'status': ['operating', 'construction']}
    ]
    """
    
    # Load data
    print("Loading data...")
    df = pd.read_excel(excel_path, sheet_name='Data')
    
    # Clean data - remove rows with missing coordinates or Country/Area
    print(f"Total rows: {len(df)}")
    df = df.dropna(subset=['Latitude', 'Longitude', 'Country/Area'])
    print(f"Rows after removing missing coordinates/country: {len(df)}")
    
    # Track used indices to avoid duplicates
    used_indices = set()
    sampled_dfs = []
    
    # Process each criterion
    for crit in criteria:
        print(f"\nProcessing criterion: {crit}")
        
        # Start with full dataframe
        mask = pd.Series([True] * len(df), index=df.index)
        
        # Apply location filters (country > subregion > region hierarchy)
        if 'country' in crit:
            mask &= df['Country/Area'].str.contains(crit['country'], case=False, na=False)
            location_type = 'country'
            location_name = crit['country']
        elif 'subregion' in crit:
            mask &= df['Subregion'].str.contains(crit['subregion'], case=False, na=False)
            location_type = 'subregion'
            location_name = crit['subregion']
        elif 'region' in crit:
            mask &= df['Region'].str.contains(crit['region'], case=False, na=False)
            location_type = 'region'
            location_name = crit['region']
        else:
            print("  Warning: No location specified (region/subregion/country), skipping")
            continue
        
        # Apply status filter if specified
        if crit.get('status') is not None:
            status_mask = df['Status'].isin(crit['status'])
            mask &= status_mask
        
        # Get matching rows that haven't been used
        available_df = df[mask & ~df.index.isin(used_indices)]
        
        print(f"  Found {len(available_df)} available rows for {location_type}='{location_name}'")
        
        # Sample requested number
        n_samples = min(crit['n'], len(available_df))
        if n_samples > 0:
            sampled = available_df.sample(n=n_samples, random_state=None)
            sampled_dfs.append(sampled)
            used_indices.update(sampled.index)
            print(f"  Sampled {n_samples} locations")
        else:
            print(f"  Warning: Not enough data to sample {crit['n']} locations")
    
    # Combine all samples
    if not sampled_dfs:
        print("\nNo samples collected!")
        return
    
    result_df = pd.concat(sampled_dfs, ignore_index=True)
    print(f"\nTotal sampled locations: {len(result_df)}")
    
    # Create simple CSV with just lat/lon
    csv_df = result_df[['Latitude', 'Longitude']].copy()
    csv_df.to_csv(output_csv, index=False)
    print(f"Saved simple CSV to: {output_csv}")
    
    # Create detailed Excel with all important columns
    detailed_columns = [
        'Country/Area', 'Region', 'Subregion', 'Project Name',
        'Status', 'Capacity (MW)', 'Latitude', 'Longitude',
        'Web URL', 'Wiki URL'
    ]
    
    # Only keep columns that exist
    existing_columns = [col for col in detailed_columns if col in result_df.columns]
    detailed_df = result_df[existing_columns].copy()
    
    detailed_df.to_excel(output_excel, index=False, sheet_name='Sampled Locations')
    print(f"Saved detailed Excel to: {output_excel}")
    
    # Print summary by region
    print("\nSummary by Region:")
    print(result_df['Region'].value_counts())
    
    return result_df


# Example usage
if __name__ == "__main__":
    
    # Define your criteria here
    criteria = [
        {'region': 'Europe', 'n': 2000, 'status': ['operating']},
        {'region': 'Asia', 'n': 1000, 'status': ['operating']},
        {'region': 'Africa', 'n': 1000, 'status': ['operating']},
        {'region': 'Americas', 'n': 1000, 'status': ['operating']},
        #{'country': 'Portugal', 'n': 10, 'status': None},
        #{'region': 'Asia', 'n': 200, 'status': ['operating', 'construction']},
    ]
    
    # Run sampling
    result = sample_wind_locations(
        excel_path='Global-Wind-Power-Tracker-February-2025.xlsx',
        criteria=criteria,
        output_csv='wind_locations.csv',
        output_excel='wind_locations_detailed.xlsx'
    )