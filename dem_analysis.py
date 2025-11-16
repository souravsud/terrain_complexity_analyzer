import rasterio
import os
from pathlib import Path
import numpy as np
from rasterio import plot
from rasterio.warp import calculate_default_transform, reproject, Resampling
from rasterio.crs import CRS
from rasterio.transform import array_bounds
import matplotlib.pyplot as plt

def inspect_dem(data, profile, utm_crs, index, lat, lon, plots_folder, verbose=False):
    
    # Reproject to UTM
    data_utm, profile_utm = reproject_raster_to_utm(data, profile, utm_crs, verbose)
    transform = profile_utm['transform']

    dx = abs(transform.a)
    dy = abs(transform.e)
    
    metrics, data_cropped, grad_data = calculate_metrics(data_utm, dx, dy, verbose)
    
    plot_map(data_cropped, grad_data, profile_utm, index, lat, lon, plots_folder)

    return metrics

def plot_map(data, grad_data, profile, index, lat, lon, out_dir):
    
    # Generate meaningful filename
    from fetchData.download_raster import format_coord
    lat_str = format_coord(lat, is_lat=True, precision=3)
    lon_str = format_coord(lon, is_lat=False, precision=3)
    filename = f"terrain_{(index+1):04d}_{lat_str}_{lon_str}.png"
    
    fig = plt.figure(figsize=(14, 6))
    
    ax1 = fig.add_subplot(121)
    plot.show(data, transform=profile["transform"], ax=ax1, 
              cmap='viridis', vmin=0, vmax=680)
    ax1.set_title('Terrain map')
    ax1.set_xlabel("Eastings (m)")
    ax1.set_ylabel("Northings (m)")
    im1 = ax1.get_images()[0]
    fig.colorbar(im1, ax=ax1, label='Elevation (m)', shrink=0.8)
    
    ax2 = fig.add_subplot(122)
    plot.show(grad_data, transform=profile["transform"], ax=ax2,
              cmap='coolwarm', vmin=0, vmax=1.35)
    ax2.set_title('Gradient map')
    ax2.set_xlabel("Eastings (m)")
    ax2.set_ylabel("Northings (m)")
    im2 = ax2.get_images()[0]
    fig.colorbar(im2, ax=ax2, label='Gradient (m/m)', shrink=0.8)
    
    plt.tight_layout()
    save_path = os.path.join(out_dir, filename)
    plt.savefig(save_path, dpi=150)
    plt.close()
     

def calculate_metrics(data, dx, dy, verbose=False):
    
    # Mask edges to avoid reprojection artifacts
    # Exclude 20% border on each side
    h, w = data.shape
    margin_h = int(h * 0.2)
    margin_w = int(w * 0.2)
    data_cropped = data[margin_h:-margin_h, margin_w:-margin_w]
    
    # Also mask any NaN/nodata values
    valid_mask = ~np.isnan(data_cropped)
    
    metrics = {}
    
    dzdx, dzdy = np.gradient(data_cropped, dx, dy, edge_order=1)
    grad_mag = np.sqrt(dzdx**2 + dzdy**2)
    
    z_max = np.max(data_cropped[valid_mask])
    z_min = np.min(data_cropped[valid_mask])
    z_std = np.std(data_cropped[valid_mask])
    
    mean_grad = np.mean(grad_mag[valid_mask])
    median_grad = np.median(grad_mag[valid_mask])
    max_grad = np.max(grad_mag[valid_mask])

    # FIX: Compute second derivatives for Laplacian
    d2z_dx2 = np.gradient(dzdx, dx, axis=1, edge_order=1)
    d2z_dy2 = np.gradient(dzdy, dy, axis=0, edge_order=1)
    lap = d2z_dx2 + d2z_dy2
    mean_abs_lap = np.mean(np.abs(lap[valid_mask]))

    slope_deg = np.degrees(np.arctan(grad_mag))
    frac_slope = np.mean(slope_deg[valid_mask] > 10.0)

    mean_slope = np.mean(slope_deg[valid_mask])
    median_slope = np.median(slope_deg[valid_mask])
    max_slope = np.max(slope_deg[valid_mask])
    
    metrics = {
        'z_max': z_max,
        'z_min': z_min,
        'z_std': z_std,
        'grad_avg': mean_grad,
        'grad_med': median_grad,
        'grad_max': max_grad,
        'slope_avg': mean_slope,
        'slope_med': median_slope,
        'slope_max': max_slope,
        'lap_avg': mean_abs_lap,
        'high_slope_frac': frac_slope,
    }
    
    if verbose:
        print("Mean, median, max gradient =", mean_grad, median_grad, max_grad)
        print("Mean, median, max slope (deg) =", mean_slope, median_slope, max_slope)
        print("Mean laplacian =", mean_abs_lap)
        print("Fraction of high slope area =", frac_slope)
        
    return metrics, data_cropped, grad_mag
    
    
def reproject_raster_to_utm(data: np.ndarray, profile: dict, utm_crs: CRS, verbose: bool = False):
    """
    Reproject raster data from EPSG:4326 to UTM
    Returns:
        (reprojected_data, reprojected_profile)
    """
    src_crs = profile['crs']
    
    # Calculate transform and dimensions for UTM
    bounds = array_bounds(profile['height'], profile['width'], profile['transform'])
    transform, width, height = calculate_default_transform(
        src_crs, 
        utm_crs, 
        profile['width'], 
        profile['height'],
        *bounds
    )
    
    # Update profile for UTM
    utm_profile = profile.copy()
    utm_profile.update({
        'crs': utm_crs,
        'transform': transform,
        'width': width,
        'height': height
    })
    
    # Create output array
    reprojected_data = np.empty((height, width), dtype=data.dtype)
    
    # Perform reprojection
    reproject(
        source=data,
        destination=reprojected_data,
        src_transform=profile['transform'],
        src_crs=src_crs,
        dst_transform=transform,
        dst_crs=utm_crs,
        resampling=Resampling.bilinear
    )
    
    if verbose:
        print(f"Reprojected to UTM: {width}x{height} pixels")
    
    return reprojected_data, utm_profile
if __name__ == '__main__':
    inspect_dem("/Users/ssudhakaran/Documents/Simulations/2025/windDataset_locationList/Data/downloads/terrain_0001_N51_273_E004_286/terrain_0001_glo_30_N51_273_E004_286_30km_raw.tif")