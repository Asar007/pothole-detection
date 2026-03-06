"""
Geocoding and authority routing for pothole complaints.
Uses Nominatim (OpenStreetMap) for reverse geocoding.
"""

import os
import requests
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass
from urllib.parse import urlencode


@dataclass
class GeocodingResult:
    """Reverse geocoding result."""
    display_name: str
    road: Optional[str]
    suburb: Optional[str]
    city: Optional[str]
    district: Optional[str]
    state: Optional[str]
    postcode: Optional[str]
    country: str
    road_type: Optional[str]  # highway, state_road, city_road, etc.

    def to_dict(self) -> Dict[str, Any]:
        return {
            'display_name': self.display_name,
            'road': self.road,
            'suburb': self.suburb,
            'city': self.city,
            'district': self.district,
            'state': self.state,
            'postcode': self.postcode,
            'country': self.country,
            'road_type': self.road_type
        }


class NominatimGeocoder:
    """
    Reverse geocoder using Nominatim (OpenStreetMap).

    Note: For production, consider self-hosting Nominatim or using
    a commercial geocoding service for better rate limits.
    """

    BASE_URL = "https://nominatim.openstreetmap.org/reverse"
    USER_AGENT = "PotholeDetectionSystem/1.0"

    # Rate limiting (1 request per second for Nominatim policy)
    REQUEST_DELAY = 1.0

    def __init__(self, user_agent: Optional[str] = None):
        """
        Initialize geocoder.

        Args:
            user_agent: Custom user agent string
        """
        self.user_agent = user_agent or self.USER_AGENT
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': self.user_agent})

    def reverse_geocode(
        self,
        latitude: float,
        longitude: float,
        zoom: int = 18
    ) -> Optional[GeocodingResult]:
        """
        Reverse geocode coordinates to address.

        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            zoom: Zoom level (18 = building level, 16 = street)

        Returns:
            GeocodingResult or None if failed
        """
        params = {
            'lat': latitude,
            'lon': longitude,
            'format': 'json',
            'zoom': zoom,
            'addressdetails': 1
        }

        try:
            response = self.session.get(
                self.BASE_URL,
                params=params,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()

            if 'error' in data:
                print(f"Geocoding error: {data['error']}")
                return None

            address = data.get('address', {})

            # Extract road type from tags
            road_type = self._determine_road_type(address, data.get('type', ''))

            return GeocodingResult(
                display_name=data.get('display_name', ''),
                road=address.get('road') or address.get('highway'),
                suburb=address.get('suburb') or address.get('neighbourhood'),
                city=address.get('city') or address.get('town') or address.get('village'),
                district=address.get('state_district') or address.get('county'),
                state=address.get('state'),
                postcode=address.get('postcode'),
                country=address.get('country', 'India'),
                road_type=road_type
            )

        except requests.RequestException as e:
            print(f"Geocoding request failed: {e}")
            return None
        except (KeyError, ValueError) as e:
            print(f"Geocoding parse error: {e}")
            return None

    def _determine_road_type(self, address: Dict, osm_type: str) -> str:
        """
        Determine road type for authority routing.

        Returns: 'national_highway', 'state_highway', 'city_road', 'village_road'
        """
        road_name = address.get('road', '').lower()

        # National Highway indicators
        if any(x in road_name for x in ['nh ', 'nh-', 'national highway']):
            return 'national_highway'

        # State Highway indicators
        if any(x in road_name for x in ['sh ', 'sh-', 'state highway', 'mdr']):
            return 'state_highway'

        # City/municipal road indicators
        if address.get('city') or address.get('town'):
            return 'city_road'

        # Village/rural road
        if address.get('village'):
            return 'village_road'

        # Default to city road
        return 'city_road'


def get_authority_for_location(
    geocoding_result: GeocodingResult
) -> Tuple[str, str, str]:
    """
    Determine appropriate authority based on road type and location.

    Returns:
        Tuple of (authority_type, authority_name, authority_email)
    """
    road_type = geocoding_result.road_type
    state = geocoding_result.state or 'Unknown'
    district = geocoding_result.district or geocoding_result.city or 'Unknown'

    # Authority mapping based on road type
    if road_type == 'national_highway':
        return (
            'NHAI',
            f'National Highways Authority of India - {state}',
            get_nhai_email(state)
        )
    elif road_type == 'state_highway':
        return (
            'PWD',
            f'Public Works Department - {state}',
            get_pwd_email(state)
        )
    else:
        # Municipal/city roads
        return (
            'Municipal',
            f'Municipal Corporation - {district}',
            get_municipal_email(district, state)
        )


def get_nhai_email(state: str) -> str:
    """Get NHAI regional office email for state."""
    # NHAI regional office mapping
    nhai_emails = {
        'Maharashtra': 'ro.maharashtra@nhai.org',
        'Karnataka': 'ro.karnataka@nhai.org',
        'Tamil Nadu': 'ro.tamilnadu@nhai.org',
        'Gujarat': 'ro.gujarat@nhai.org',
        'Rajasthan': 'ro.rajasthan@nhai.org',
        'Uttar Pradesh': 'ro.up@nhai.org',
        'Madhya Pradesh': 'ro.mp@nhai.org',
        'West Bengal': 'ro.wb@nhai.org',
        'Delhi': 'ro.delhi@nhai.org',
        'Andhra Pradesh': 'ro.ap@nhai.org',
        'Telangana': 'ro.telangana@nhai.org',
        'Kerala': 'ro.kerala@nhai.org',
    }
    # Default to central office
    return nhai_emails.get(state, 'grievance@nhai.org')


def get_pwd_email(state: str) -> str:
    """Get PWD email for state."""
    # State PWD email mapping
    pwd_emails = {
        'Maharashtra': 'pwd.maharashtra@gov.in',
        'Karnataka': 'pwd.karnataka@gov.in',
        'Tamil Nadu': 'pwd.tn@gov.in',
        'Gujarat': 'pwd.gujarat@gov.in',
        'Rajasthan': 'pwd.rajasthan@gov.in',
        'Uttar Pradesh': 'pwd.up@gov.in',
        'Madhya Pradesh': 'pwd.mp@gov.in',
        'West Bengal': 'pwd.wb@gov.in',
        'Delhi': 'pwd.delhi@gov.in',
        'Andhra Pradesh': 'pwd.ap@gov.in',
        'Telangana': 'pwd.telangana@gov.in',
        'Kerala': 'pwd.kerala@gov.in',
        'Bihar': 'pwd.bihar@gov.in',
        'Punjab': 'pwd.punjab@gov.in',
        'Haryana': 'pwd.haryana@gov.in',
    }
    return pwd_emails.get(state, 'cpgrams@nic.in')


def get_municipal_email(district: str, state: str) -> str:
    """Get municipal corporation email."""
    # Major city municipal emails
    municipal_emails = {
        'Mumbai': 'commissioner@mcgm.gov.in',
        'Delhi': 'commissioner@mcd.gov.in',
        'Bangalore': 'commissioner@bbmp.gov.in',
        'Chennai': 'commissioner@chennaicorporation.gov.in',
        'Hyderabad': 'commissioner@ghmc.gov.in',
        'Pune': 'commissioner@punecorporation.org',
        'Ahmedabad': 'commissioner@ahmedabadcity.gov.in',
        'Kolkata': 'commissioner@kmcgov.in',
        'Jaipur': 'commissioner@jaipurmc.org',
        'Lucknow': 'commissioner@nagarnigamlko.com',
    }

    # Check if district matches a major city
    for city, email in municipal_emails.items():
        if city.lower() in district.lower():
            return email

    # Default to state grievance portal
    return get_pwd_email(state)


def format_address_for_complaint(
    geocoding_result: GeocodingResult,
    latitude: float,
    longitude: float
) -> Dict[str, str]:
    """
    Format address for inclusion in complaint form.

    Returns:
        Dict with formatted address components
    """
    # Build location line
    location_parts = []
    if geocoding_result.road:
        location_parts.append(geocoding_result.road)
    if geocoding_result.suburb:
        location_parts.append(geocoding_result.suburb)
    if geocoding_result.city:
        location_parts.append(geocoding_result.city)
    if geocoding_result.district:
        location_parts.append(geocoding_result.district)
    if geocoding_result.state:
        location_parts.append(geocoding_result.state)
    if geocoding_result.postcode:
        location_parts.append(f"PIN: {geocoding_result.postcode}")

    return {
        'full_address': ', '.join(location_parts) if location_parts else geocoding_result.display_name,
        'road_name': geocoding_result.road or 'Unknown Road',
        'area': geocoding_result.suburb or geocoding_result.city or 'Unknown Area',
        'city': geocoding_result.city or geocoding_result.district or 'Unknown City',
        'district': geocoding_result.district or 'Unknown District',
        'state': geocoding_result.state or 'Unknown State',
        'pincode': geocoding_result.postcode or '',
        'coordinates': f"{latitude:.6f}, {longitude:.6f}",
        'google_maps_link': f"https://www.google.com/maps?q={latitude},{longitude}"
    }


# Singleton geocoder for Lambda reuse
_geocoder: Optional[NominatimGeocoder] = None


def get_geocoder() -> NominatimGeocoder:
    """Get or create geocoder singleton."""
    global _geocoder
    if _geocoder is None:
        _geocoder = NominatimGeocoder()
    return _geocoder
