# GenerateInput/dem_downloader.py
import math
from pathlib import Path
import rasterio
from rasterio import plot
from rasterio.merge import merge
import matplotlib.pyplot as plt
from dem_stitcher.stitcher import stitch_dem
import os

from .reproject_raster import save_utm_metadata, reproject_raster_to_utm, get_utm_crs

R = 6_371_000.0  # Earth's mean radius in meters

class DEMDownloader:
    """Handles DEM downloading with configurable options"""
    
    def __init__(self, config):
        self.config = config
    
    def log(self, message):
        """Conditional logging"""
        if self.config.verbose:
            print(message)
    
    def download_single_location(self, lat, lon, index, out_dir):
        """Download DEM for a single coordinate pair"""
        self.log(f"Downloading DEM for lat={lat}, lon={lon}")
        
        return download_square_data(
            index=index,
            center_lon=lon,
            center_lat=lat,
            side_km=self.config.side_length_km,
            dem_name=self.config.dem_name,
            dst_ellipsoidal_height=self.config.dst_ellipsoidal_height,
            dst_area_or_point=self.config.dst_area_or_point,
            out_dir=out_dir,
            verbose=self.config.verbose,
            save_raw=self.config.save_raw_files
        )

# Utility functions
def format_coord(value: float, is_lat: bool, precision: int = 5) -> str:
    """Format a latitude or longitude into a fixed-width, signed, filesystem-safe string."""
    if is_lat:
        hemi = "N" if value >= 0 else "S"
        width = 2
    else:
        hemi = "E" if value >= 0 else "W"
        width = 3

    abs_val = abs(value)
    deg = int(math.floor(abs_val))
    frac = abs_val - deg
    frac_int = int(round(frac * (10 ** precision)))

    deg_str = f"{deg:0{width}d}"
    frac_str = f"{frac_int:0{precision}d}"

    return f"{hemi}{deg_str}_{frac_str}"

def create_file_name(lat: float, lon: float, index: int) -> str:
    #Save folder for each location
    lat_str = format_coord(lat, is_lat=True, precision=3)
    lon_str = format_coord(lon, is_lat=False, precision=3)
    folder_name = f"terrain_{(index+1):04d}_{lat_str}_{lon_str}"
    return folder_name

def latlon_offset(lat: float, lon: float, dy_m: float, dx_m: float) -> tuple[float, float]:
    """Move a point northwards by dy_m meters and eastwards by dx_m meters."""
    dlat_rad = dy_m / R
    dlon_rad = dx_m / (R * math.cos(math.radians(lat)))

    new_lat = lat + math.degrees(dlat_rad)
    new_lon = lon + math.degrees(dlon_rad)
    return new_lat, new_lon

def _calculate_bounds(side_km, center_lat,center_lon):
    
    half = (side_km * 1000) / 2
    
    corners = [
        latlon_offset(center_lat, center_lon, +half, +half),
        latlon_offset(center_lat, center_lon, +half, -half),
        latlon_offset(center_lat, center_lon, -half, -half),
        latlon_offset(center_lat, center_lon, -half, +half),
    ]
    
    lats = [pt[0] for pt in corners]
    lons = [pt[1] for pt in corners]
    min_lat, max_lat = min(lats), max(lats)
    min_lon, max_lon = min(lons), max(lons)
    bounds = [min_lon, min_lat, max_lon, max_lat]

    return bounds, corners

def _generate_filename(index,center_lat, center_lon,out_dir,side_km, source, prefix):
    
    out_path = Path(out_dir)
    out_path.mkdir(exist_ok=True, parents=True)
    lat_str = format_coord(center_lat, is_lat=True, precision=3)
    lon_str = format_coord(center_lon, is_lat=False, precision=3)
    side_str = f"{int(side_km)}km" if side_km.is_integer() else f"{side_km:.1f}km"
    file_name = f"{prefix}_{(index+1):04d}_{source}_{lat_str}_{lon_str}_{side_str}.tif"
    
    out_file = out_path / file_name
    
    return out_file
    
def download_square_data(
        index: int,
        center_lon: float,
        center_lat: float,
        side_km: float,
        dem_name: str = "glo_30",
        dst_ellipsoidal_height: bool = True,
        dst_area_or_point: str = "Point",
        out_dir: str = "out",
        verbose: bool = False,
        save_raw: bool = False,
    ):

    bounds, corners = _calculate_bounds(side_km, center_lat, center_lon)
    
    utm_crs = get_utm_crs(center_lon, center_lat)
    
    dem_out_file = Path(out_dir) / 'terrain_dem.tif'  # Use Path instead
    
    if verbose:
        print("Downloading DEM data...")
    
    data, profile = stitch_dem(
        bounds,
        dem_name=dem_name,
        dst_ellipsoidal_height=dst_ellipsoidal_height,
        dst_area_or_point=dst_area_or_point
    )
    
    if save_raw:
        raw_dem_file = dem_out_file.parent / f"{dem_out_file.stem}_raw.tif"
        with rasterio.open(raw_dem_file, "w", **profile) as dst:
            dst.write(data, 1)
            dst.update_tags(AREA_OR_POINT=dst_area_or_point)
        print(f"Saved raw DEM (EPSG:4326) to: {raw_dem_file.resolve()}")
    
    return str(dem_out_file.resolve()), data, profile, utm_crs
    

if __name__ == "__main__":
    

    file = download_square_data(index=0,
                                center_lon=-7.73483333,        # sample longitude
                                center_lat=39.71121111,      # sample latitude
                                side_km=50,
                                out_dir = "out",
                                verbose= False,
                                show_plot = True,
                            )