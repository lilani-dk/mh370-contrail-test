"""Readers for the two night passes over MH370's turn south (7 March 2014):
Suomi-NPP VIIRS (VNP02MOD/VNP03MOD M15 10.76 um, M16 12.01 um; VNP02DNB/VNP03DNB Day/Night Band) and Aqua MODIS
(MYD021KM/MYD03 bands 31 11.03 um and 32 12.02 um). Every pixel gets its scan's time in UTC seconds of the day.
"""
import glob, json, os
import numpy as np
import h5py

# Times in the files are seconds since 1993-01-01 00:00 TAI-like ("TAI93"): UTC = 1993-01-01 + t - leap seconds since
# then (8 by March 2014: 1993-07, 1994-07, 1996-01, 1997-07, 1999-01, 2006-01, 2009-01, 2012-07).
EPOCH_DAY = (np.datetime64('2014-03-07') - np.datetime64('1993-01-01')).astype(int) * 86400
LEAP = 8

def utc_sod(t93):
    """TAI93 seconds -> UTC seconds of 7 March 2014."""
    return np.asarray(t93, float) - LEAP - EPOCH_DAY

C1, C2 = 1.191042e8, 1.4387752e4   # W um^4 m-2 sr-1, um K

def planck_bt(L, lam):
    """Brightness temperature (K) of radiance L (W m-2 sr-1 um-1) at wavelength lam (um)."""
    with np.errstate(invalid='ignore', divide='ignore'):
        return C2 / (lam * np.log1p(C1 / (lam ** 5 * L)))

def one(pattern):
    f = sorted(glob.glob(pattern))
    if not f: raise FileNotFoundError(pattern)
    return f[0]

def viirs(d, stamp):
    """VIIRS M-bands for granule stamp 'A2014066.1854': lat, lon, bt11, bt12, t (UTC s of day per line)."""
    with h5py.File(one(f'{d}/VNP02MOD.{stamp}.*.nc'), 'r') as h:
        o = h['observation_data']
        bt = {}
        for b in ('M15', 'M16'):
            dn = o[b][:]
            lut = o[b + '_brightness_temperature_lut'][:]
            v = lut[np.minimum(dn, lut.size - 1)].astype(np.float32)
            v[(dn == 65535) | (v < 0)] = np.nan
            bt[b] = v
        t_scan = h['scan_line_attributes/ev_mid_time'][:]
    with h5py.File(one(f'{d}/VNP03MOD.{stamp}.*.nc'), 'r') as h:
        g = h['geolocation_data']
        lat, lon = g['latitude'][:], g['longitude'][:]
        zen = g['sensor_zenith'][:] * 0.01
        az = g['sensor_azimuth'][:] * 0.01
    t = np.repeat(utc_sod(t_scan), 16)[:lat.shape[0]]
    lat = np.where(lat < -900, np.nan, lat); lon = np.where(lon < -900, np.nan, lon)
    return dict(name='VIIRS ' + stamp, sensor='viirs', lat=lat, lon=lon, bt11=bt['M15'], bt12=bt['M16'], t=t, lines_per_scan=16, zenith=zen, azimuth=az)

def viirs_dnb(d, stamp):
    with h5py.File(one(f'{d}/VNP02DNB.{stamp}.*.nc'), 'r') as h:
        rad = h['observation_data/DNB_observations'][:]
        t_scan = h['scan_line_attributes/ev_mid_time'][:]
    with h5py.File(one(f'{d}/VNP03DNB.{stamp}.*.nc'), 'r') as h:
        g = h['geolocation_data']
        lat, lon = g['latitude'][:], g['longitude'][:]
        zen = g['sensor_zenith'][:] * 0.01
        az = g['sensor_azimuth'][:] * 0.01
    rad = np.where(rad < -900, np.nan, rad)
    t = np.repeat(utc_sod(t_scan), 16)[:lat.shape[0]]
    return dict(name='VIIRS DNB ' + stamp, sensor='dnb', lat=np.where(lat < -900, np.nan, lat), lon=np.where(lon < -900, np.nan, lon), rad=rad, t=t, lines_per_scan=16, zenith=zen, azimuth=az)

def modis(d, stamp):
    """Aqua MODIS bands 31/32 for granule stamp 'A2014066.1905'."""
    sw = 'HDFEOS/SWATHS/MODIS_SWATH_Type_L1B/Data Fields/'
    with h5py.File(one(f'{d}/MYD021KM.{stamp}.*.nc'), 'r') as h:
        ds = h[sw + 'EV_1KM_Emissive']
        names = ds.attrs['band_names'].decode().split(',')
        sc, of = ds.attrs['radiance_scales'], ds.attrs['radiance_offsets']
        out = {}
        for b, lam in (('31', 11.03), ('32', 12.02)):
            i = names.index(b)
            dn = ds[i].astype(np.float32)
            L = sc[i] * (dn - of[i])
            L[ds[i] >= 32768] = np.nan   # 32767 and up are fill / saturated / bad
            out[b] = planck_bt(L, lam).astype(np.float32)
    with h5py.File(one(f'{d}/MYD03.{stamp}.*.nc'), 'r') as h:
        g = 'HDFEOS/SWATHS/MODIS_Swath_Type_GEO/'
        lat = h[g + 'Geolocation Fields/Latitude'][:]
        lon = h[g + 'Geolocation Fields/Longitude'][:]
        zen = h[g + 'Data Fields/SensorZenith'][:] * 0.01
        az = h[g + 'Data Fields/SensorAzimuth'][:] * 0.01
        t_scan = h['EV start time'][:]
    t = np.repeat(utc_sod(t_scan) + 0.74, 10)[:lat.shape[0]]   # the middle of the 1.477 s scan
    return dict(name='Aqua MODIS ' + stamp, sensor='modis', lat=np.where(lat < -900, np.nan, lat), lon=np.where(lon < -900, np.nan, lon), bt11=out['31'], bt12=out['32'], t=t, lines_per_scan=10, zenith=zen, azimuth=az)

def tracks(path):
    """The five modes: name -> (weight, array [[t, lat, lon], ...])."""
    j = json.load(open(path))
    return {k: (v['weight'], np.array(v['points'], float)) for k, v in j['modes'].items()}

def at(points, t):
    """Aircraft lat, lon at UTC second of day t (linear between points)."""
    return np.interp(t, points[:, 0], points[:, 1]), np.interp(t, points[:, 0], points[:, 2])

def km(lat1, lon1, lat2, lon2):
    r = np.radians
    a = np.sin(r(lat2 - lat1) / 2) ** 2 + np.cos(r(lat1)) * np.cos(r(lat2)) * np.sin(r(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(np.minimum(1, a)))

H_FL350 = 10.668   # km, 35,000 ft

def shift_km(lat, lon, dn, de):
    return lat + np.degrees(dn / 6371.0), lon + np.degrees(de / (6371.0 * np.cos(np.radians(lat))))

def parallax(lat, lon, zen, az, h_km):
    """Where something at height h_km over (lat, lon) appears in the ground-level geolocation: h tan(zenith) away from
    the satellite (az = the direction from the pixel to the satellite, degrees from north)."""
    d = h_km * np.tan(np.radians(zen))
    a = np.radians(az + 180.0)
    return shift_km(lat, lon, d * np.cos(a), d * np.sin(a))

def aircraft_in_image(p, points, h_km=H_FL350):
    """Where the aircraft appears in the image: for each scan, the aircraft's position at that scan's time, moved by the
    parallax of its height (h_km; 0 = as if on the sea), and the nearest pixel among that scan's lines. Returns the scan
    with the smallest distance (lat/lon = the aircraft's true position; app_lat/app_lon = where the image shows it)."""
    lps = p['lines_per_scan']
    best = None
    for s in range(p['lat'].shape[0] // lps):
        rows = slice(s * lps, (s + 1) * lps)
        ts = p['t'][s * lps]
        if not np.isfinite(ts) or ts < points[0, 0] or ts > points[-1, 0]: continue
        la, lo = at(points, ts)
        L, O = p['lat'][rows], p['lon'][rows]
        if not (np.nanmin(L) - 1 < la < np.nanmax(L) + 1): continue
        dd = km(L, O, la, lo)
        if np.all(np.isnan(dd)): continue
        r, c = np.unravel_index(np.nanargmin(dd), dd.shape)
        if h_km:
            ala, alo = parallax(la, lo, p['zenith'][rows][r, c], p['azimuth'][rows][r, c], h_km)
            dd = km(L, O, ala, alo)
            r, c = np.unravel_index(np.nanargmin(dd), dd.shape)
        else:
            ala, alo = la, lo
        if best is None or dd[r, c] < best['km']:
            best = dict(km=float(dd[r, c]), line=int(s * lps + r), sample=int(c), t=float(ts), lat=float(la), lon=float(lo), app_lat=float(ala), app_lon=float(alo))
    return best

def hms(t):
    t = float(t); return f'{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}'
