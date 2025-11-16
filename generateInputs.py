import os
import csv
from fetchData import DownloadConfig
from fetchData.download_raster import DEMDownloader
from fetchData.csv_utils import load_coordinates_from_csv
from dem_analysis import inspect_dem

def main():
    root_folder = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(root_folder, "wind_locations.csv")
    metrics_csv_path = os.path.join(root_folder, "terrain_metrics.csv")
    data_folder = os.path.join(root_folder, "Data")
    plots_folder = os.path.join(data_folder, "plots")
    
    os.makedirs(plots_folder, exist_ok=True)
    
    download_config = DownloadConfig(
        side_length_km=30,
        save_raw_files=False,
        verbose=True,
        show_plots=False
    )
    downloader = DEMDownloader(download_config)
    
    coordinates = load_coordinates_from_csv(csv_path, verbose=True)
    print(f"Starting complete pipeline for {len(coordinates)} locations...")
    
    # Check which indices already exist in CSV
    processed_indices = set()
    if os.path.exists(metrics_csv_path):
        with open(metrics_csv_path, "r") as f:
            reader = csv.DictReader(f)
            for row in reader:
                processed_indices.add(int(row['i']))
        print(f"Found {len(processed_indices)} already processed locations")
    
    results = []
    # Open in append mode if file exists, write mode otherwise
    file_mode = "a" if os.path.exists(metrics_csv_path) else "w"
    write_header = not os.path.exists(metrics_csv_path)
    
    with open(metrics_csv_path, file_mode, newline="") as metricsfile:
        fieldnames = ['i','lat','lon','z_max','z_min','z_std','grad_avg','grad_med','grad_max','slope_avg','slope_med','slope_max','lap_avg','high_slope_frac']
        writer = csv.DictWriter(metricsfile, fieldnames=fieldnames)
        
        if write_header:
            writer.writeheader()
        
        for i, (lat, lon) in enumerate(coordinates):
            # Skip if already processed
            if i in processed_indices:
                print(f"✓ Already processed! Skipping index {i:04d} (Lat:{lat:.3f}, Lon:{lon:.3f})")
                results.append((i, None))
                continue
            
            try:
                _, data, profile, utm_crs = downloader.download_single_location(lat, lon, i, plots_folder)
                
                metrics = inspect_dem(data, profile, utm_crs, i, lat, lon, plots_folder)
                
                output_row = {
                    "i": i,
                    "lat": lat,
                    "lon": lon,
                    **metrics
                }
                writer.writerow(output_row)
                metricsfile.flush()  # Force write to disk immediately
                results.append((i, True))
                print(f"✓ Completed index {i:04d} (Lat:{lat:.3f}, Lon:{lon:.3f})")
                
            except Exception as e:
                print(f"✗ Failed row {i}: {e}")
                results.append((i, None))
    
    successful = len([r for r in results if r[1] is not None])
    print(f"\nPipeline completed! Processed {successful}/{len(coordinates)} locations successfully.") 
    return results

if __name__ == "__main__":
    main()