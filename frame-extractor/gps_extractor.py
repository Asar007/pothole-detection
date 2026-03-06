"""
Multi-strategy GPS extraction from video files.
Supports: EXIF/XMP metadata, FFprobe, Novatek dashcam format
"""

import subprocess
import json
import re
import os
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass


@dataclass
class GPSData:
    """Extracted GPS data."""
    latitude: float
    longitude: float
    altitude: Optional[float] = None
    timestamp: Optional[str] = None
    source: str = "unknown"

    def to_dict(self) -> dict:
        return {
            'latitude': self.latitude,
            'longitude': self.longitude,
            'altitude': self.altitude,
            'timestamp': self.timestamp,
            'source': self.source
        }


class GPSExtractor:
    """Extract GPS coordinates from video files using multiple strategies."""

    def __init__(self, video_path: str):
        self.video_path = video_path

    def extract(self) -> Optional[GPSData]:
        """
        Try multiple extraction strategies in order of reliability.
        Returns GPSData if found, None otherwise.
        """
        strategies = [
            ('exif', self._extract_exif),
            ('ffprobe', self._extract_ffprobe),
            ('novatek', self._extract_novatek),
            ('gpx_sidecar', self._extract_gpx_sidecar),
        ]

        for source, extractor in strategies:
            try:
                result = extractor()
                if result:
                    result.source = source
                    return result
            except Exception as e:
                print(f"GPS extraction failed with {source}: {e}")
                continue

        return None

    def _extract_exif(self) -> Optional[GPSData]:
        """Extract GPS from EXIF/XMP metadata using exiftool."""
        try:
            result = subprocess.run(
                ['exiftool', '-j', '-GPSLatitude', '-GPSLongitude',
                 '-GPSAltitude', '-GPSDateTime', '-n', self.video_path],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode != 0:
                return None

            data = json.loads(result.stdout)
            if not data:
                return None

            metadata = data[0]
            lat = metadata.get('GPSLatitude')
            lon = metadata.get('GPSLongitude')

            if lat is None or lon is None:
                return None

            return GPSData(
                latitude=float(lat),
                longitude=float(lon),
                altitude=float(metadata.get('GPSAltitude')) if metadata.get('GPSAltitude') else None,
                timestamp=metadata.get('GPSDateTime')
            )

        except (subprocess.TimeoutExpired, json.JSONDecodeError, ValueError):
            return None

    def _extract_ffprobe(self) -> Optional[GPSData]:
        """Extract GPS from video metadata using ffprobe."""
        try:
            result = subprocess.run(
                ['ffprobe', '-v', 'quiet', '-print_format', 'json',
                 '-show_format', self.video_path],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode != 0:
                return None

            data = json.loads(result.stdout)
            tags = data.get('format', {}).get('tags', {})

            # Try different tag formats
            lat = lon = None

            # Apple format
            if 'com.apple.quicktime.location.ISO6709' in tags:
                iso6709 = tags['com.apple.quicktime.location.ISO6709']
                lat, lon = self._parse_iso6709(iso6709)

            # Android format
            if lat is None and 'location' in tags:
                location = tags['location']
                lat, lon = self._parse_iso6709(location)

            # Standard GPS tags
            if lat is None:
                lat = tags.get('GPSLatitude') or tags.get('gps_latitude')
                lon = tags.get('GPSLongitude') or tags.get('gps_longitude')

            if lat is None or lon is None:
                return None

            return GPSData(
                latitude=float(lat),
                longitude=float(lon)
            )

        except (subprocess.TimeoutExpired, json.JSONDecodeError, ValueError):
            return None

    def _extract_novatek(self) -> Optional[GPSData]:
        """
        Extract GPS from Novatek dashcam NMEA data embedded in video.
        Novatek cameras embed GPS in a subtitle track or metadata stream.
        """
        try:
            # First, check if there's a GPS data stream
            result = subprocess.run(
                ['ffprobe', '-v', 'quiet', '-print_format', 'json',
                 '-show_streams', self.video_path],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode != 0:
                return None

            data = json.loads(result.stdout)
            streams = data.get('streams', [])

            # Look for subtitle/data streams that might contain GPS
            gps_stream = None
            for stream in streams:
                codec_type = stream.get('codec_type', '')
                codec_name = stream.get('codec_name', '')
                if codec_type in ('subtitle', 'data') or 'gps' in codec_name.lower():
                    gps_stream = stream.get('index')
                    break

            if gps_stream is None:
                # Try extracting from first few frames' metadata
                return self._extract_novatek_fallback()

            # Extract the GPS stream
            result = subprocess.run(
                ['ffmpeg', '-i', self.video_path, '-map', f'0:{gps_stream}',
                 '-f', 'rawvideo', '-c', 'copy', '-'],
                capture_output=True,
                timeout=30
            )

            if result.stdout:
                return self._parse_nmea_data(result.stdout.decode('utf-8', errors='ignore'))

        except (subprocess.TimeoutExpired, json.JSONDecodeError):
            pass

        return None

    def _extract_novatek_fallback(self) -> Optional[GPSData]:
        """
        Fallback: Read raw bytes from video looking for NMEA sentences.
        """
        try:
            with open(self.video_path, 'rb') as f:
                # Read first 10MB looking for NMEA data
                chunk = f.read(10 * 1024 * 1024)
                text = chunk.decode('utf-8', errors='ignore')
                return self._parse_nmea_data(text)
        except Exception:
            return None

    def _extract_gpx_sidecar(self) -> Optional[GPSData]:
        """Check for GPX sidecar file with same name."""
        base_path = os.path.splitext(self.video_path)[0]
        gpx_path = base_path + '.gpx'

        if not os.path.exists(gpx_path):
            return None

        try:
            import xml.etree.ElementTree as ET
            tree = ET.parse(gpx_path)
            root = tree.getroot()

            # Handle namespace
            ns = {'gpx': 'http://www.topografix.com/GPX/1/1'}

            # Find first trackpoint
            for trkpt in root.findall('.//gpx:trkpt', ns) or root.findall('.//trkpt'):
                lat = trkpt.get('lat')
                lon = trkpt.get('lon')
                if lat and lon:
                    ele = trkpt.find('gpx:ele', ns) or trkpt.find('ele')
                    time_elem = trkpt.find('gpx:time', ns) or trkpt.find('time')
                    return GPSData(
                        latitude=float(lat),
                        longitude=float(lon),
                        altitude=float(ele.text) if ele is not None else None,
                        timestamp=time_elem.text if time_elem is not None else None
                    )

        except Exception:
            pass

        return None

    def _parse_iso6709(self, iso_string: str) -> Tuple[Optional[float], Optional[float]]:
        """Parse ISO 6709 location string (e.g., +12.345-098.765/)"""
        # Pattern: +/-DD.DDD+/-DDD.DDD or with more precision
        pattern = r'([+-]?\d+\.?\d*?)([+-]\d+\.?\d*)'
        match = re.search(pattern, iso_string)
        if match:
            return float(match.group(1)), float(match.group(2))
        return None, None

    def _parse_nmea_data(self, data: str) -> Optional[GPSData]:
        """Parse NMEA sentences to extract GPS coordinates."""
        # Look for GGA or RMC sentences
        patterns = [
            # GGA: $GPGGA,time,lat,N/S,lon,E/W,...
            r'\$G[PN]GGA,[\d.]*,(\d+\.\d+),([NS]),(\d+\.\d+),([EW])',
            # RMC: $GPRMC,time,status,lat,N/S,lon,E/W,...
            r'\$G[PN]RMC,[\d.]*,[AV],(\d+\.\d+),([NS]),(\d+\.\d+),([EW])',
        ]

        for pattern in patterns:
            match = re.search(pattern, data)
            if match:
                lat_raw, lat_dir, lon_raw, lon_dir = match.groups()

                # Convert NMEA format (DDMM.MMMM) to decimal degrees
                lat = self._nmea_to_decimal(lat_raw, lat_dir)
                lon = self._nmea_to_decimal(lon_raw, lon_dir)

                if lat is not None and lon is not None:
                    return GPSData(latitude=lat, longitude=lon)

        return None

    def _nmea_to_decimal(self, coord: str, direction: str) -> Optional[float]:
        """Convert NMEA coordinate format to decimal degrees."""
        try:
            # NMEA format: DDMM.MMMM or DDDMM.MMMM
            coord_float = float(coord)
            degrees = int(coord_float / 100)
            minutes = coord_float - (degrees * 100)
            decimal = degrees + (minutes / 60)

            if direction in ('S', 'W'):
                decimal = -decimal

            return decimal
        except ValueError:
            return None


def extract_gps_from_video(video_path: str) -> Optional[Dict[str, Any]]:
    """
    Convenience function to extract GPS from video.
    Returns dict with latitude, longitude, altitude, source or None.
    """
    extractor = GPSExtractor(video_path)
    result = extractor.extract()
    return result.to_dict() if result else None
