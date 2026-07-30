"""India location hierarchy for automated geographic crawling.

Structure supports State → District → City/Town expansion.
Village-level nodes can be appended without changing the engine.
"""
from __future__ import annotations

from engine.models import GeoLocation

# Curated high-coverage locations for India education discovery.
# Format: state -> list of (district, city)
INDIA_LOCATIONS: dict[str, list[tuple[str, str]]] = {
    "Andhra Pradesh": [
        ("Visakhapatnam", "Visakhapatnam"),
        ("Vijayawada", "Vijayawada"),
        ("Guntur", "Guntur"),
        ("Nellore", "Nellore"),
        ("Kurnool", "Kurnool"),
        ("Tirupati", "Tirupati"),
        ("Rajahmundry", "Rajahmundry"),
        ("Kakinada", "Kakinada"),
        ("Anantapur", "Anantapur"),
        ("Eluru", "Eluru"),
    ],
    "Telangana": [
        ("Hyderabad", "Hyderabad"),
        ("Hyderabad", "Secunderabad"),
        ("Warangal", "Warangal"),
        ("Nizamabad", "Nizamabad"),
        ("Karimnagar", "Karimnagar"),
        ("Khammam", "Khammam"),
        ("Mahbubnagar", "Mahbubnagar"),
        ("Nalgonda", "Nalgonda"),
        ("Rangareddy", "Gachibowli"),
        ("Medchal", "Kompally"),
    ],
    "Tamil Nadu": [
        ("Chennai", "Chennai"),
        ("Coimbatore", "Coimbatore"),
        ("Madurai", "Madurai"),
        ("Tiruchirappalli", "Tiruchirappalli"),
        ("Salem", "Salem"),
        ("Tirunelveli", "Tirunelveli"),
        ("Erode", "Erode"),
        ("Vellore", "Vellore"),
        ("Thoothukudi", "Thoothukudi"),
        ("Thanjavur", "Thanjavur"),
    ],
    "Karnataka": [
        ("Bengaluru Urban", "Bengaluru"),
        ("Mysuru", "Mysuru"),
        ("Mangaluru", "Mangaluru"),
        ("Hubballi", "Hubballi"),
        ("Belagavi", "Belagavi"),
        ("Kalaburagi", "Kalaburagi"),
        ("Ballari", "Ballari"),
        ("Davangere", "Davangere"),
        ("Shivamogga", "Shivamogga"),
        ("Tumakuru", "Tumakuru"),
    ],
    "Kerala": [
        ("Thiruvananthapuram", "Thiruvananthapuram"),
        ("Ernakulam", "Kochi"),
        ("Kozhikode", "Kozhikode"),
        ("Thrissur", "Thrissur"),
        ("Kollam", "Kollam"),
        ("Kannur", "Kannur"),
        ("Alappuzha", "Alappuzha"),
        ("Palakkad", "Palakkad"),
        ("Malappuram", "Malappuram"),
        ("Kottayam", "Kottayam"),
    ],
    "Maharashtra": [
        ("Mumbai", "Mumbai"),
        ("Pune", "Pune"),
        ("Nagpur", "Nagpur"),
        ("Nashik", "Nashik"),
        ("Thane", "Thane"),
        ("Aurangabad", "Aurangabad"),
        ("Solapur", "Solapur"),
        ("Kolhapur", "Kolhapur"),
        ("Amravati", "Amravati"),
        ("Navi Mumbai", "Navi Mumbai"),
    ],
    "Gujarat": [
        ("Ahmedabad", "Ahmedabad"),
        ("Surat", "Surat"),
        ("Vadodara", "Vadodara"),
        ("Rajkot", "Rajkot"),
        ("Bhavnagar", "Bhavnagar"),
        ("Jamnagar", "Jamnagar"),
        ("Gandhinagar", "Gandhinagar"),
        ("Junagadh", "Junagadh"),
        ("Anand", "Anand"),
        ("Mehsana", "Mehsana"),
    ],
    "Rajasthan": [
        ("Jaipur", "Jaipur"),
        ("Jodhpur", "Jodhpur"),
        ("Udaipur", "Udaipur"),
        ("Kota", "Kota"),
        ("Ajmer", "Ajmer"),
        ("Bikaner", "Bikaner"),
        ("Alwar", "Alwar"),
        ("Bhilwara", "Bhilwara"),
        ("Sikar", "Sikar"),
        ("Bharatpur", "Bharatpur"),
    ],
    "Uttar Pradesh": [
        ("Lucknow", "Lucknow"),
        ("Kanpur Nagar", "Kanpur"),
        ("Varanasi", "Varanasi"),
        ("Agra", "Agra"),
        ("Prayagraj", "Prayagraj"),
        ("Ghaziabad", "Ghaziabad"),
        ("Noida", "Noida"),
        ("Meerut", "Meerut"),
        ("Bareilly", "Bareilly"),
        ("Aligarh", "Aligarh"),
    ],
    "Delhi": [
        ("New Delhi", "New Delhi"),
        ("Central Delhi", "Connaught Place"),
        ("South Delhi", "Saket"),
        ("South West Delhi", "Dwarka"),
        ("East Delhi", "Laxmi Nagar"),
        ("North Delhi", "Rohini"),
        ("West Delhi", "Janakpuri"),
        ("North West Delhi", "Pitampura"),
        ("Shahdara", "Shahdara"),
        ("South East Delhi", "Okhla"),
    ],
    "West Bengal": [
        ("Kolkata", "Kolkata"),
        ("Howrah", "Howrah"),
        ("North 24 Parganas", "Barasat"),
        ("South 24 Parganas", "Budge Budge"),
        ("Paschim Bardhaman", "Durgapur"),
        ("Purba Bardhaman", "Bardhaman"),
        ("Darjeeling", "Siliguri"),
        ("Paschim Medinipur", "Kharagpur"),
        ("Nadia", "Krishnanagar"),
        ("Hooghly", "Chandannagar"),
    ],
    "Madhya Pradesh": [
        ("Bhopal", "Bhopal"),
        ("Indore", "Indore"),
        ("Jabalpur", "Jabalpur"),
        ("Gwalior", "Gwalior"),
        ("Ujjain", "Ujjain"),
        ("Sagar", "Sagar"),
        ("Rewa", "Rewa"),
        ("Satna", "Satna"),
        ("Ratlam", "Ratlam"),
        ("Dewas", "Dewas"),
    ],
    "Bihar": [
        ("Patna", "Patna"),
        ("Gaya", "Gaya"),
        ("Muzaffarpur", "Muzaffarpur"),
        ("Bhagalpur", "Bhagalpur"),
        ("Darbhanga", "Darbhanga"),
        ("Purnia", "Purnia"),
        ("Nalanda", "Bihar Sharif"),
        ("Begusarai", "Begusarai"),
        ("Ara", "Ara"),
        ("Katihar", "Katihar"),
    ],
    "Odisha": [
        ("Khordha", "Bhubaneswar"),
        ("Cuttack", "Cuttack"),
        ("Ganjam", "Berhampur"),
        ("Sambalpur", "Sambalpur"),
        ("Rourkela", "Rourkela"),
        ("Balasore", "Balasore"),
        ("Puri", "Puri"),
        ("Bargarh", "Bargarh"),
        ("Koraput", "Jeypore"),
        ("Balangir", "Balangir"),
    ],
    "Punjab": [
        ("Ludhiana", "Ludhiana"),
        ("Amritsar", "Amritsar"),
        ("Jalandhar", "Jalandhar"),
        ("Patiala", "Patiala"),
        ("Mohali", "Mohali"),
        ("Bathinda", "Bathinda"),
        ("Pathankot", "Pathankot"),
        ("Hoshiarpur", "Hoshiarpur"),
        ("Moga", "Moga"),
        ("Firozpur", "Firozpur"),
    ],
    "Haryana": [
        ("Gurugram", "Gurugram"),
        ("Faridabad", "Faridabad"),
        ("Panipat", "Panipat"),
        ("Ambala", "Ambala"),
        ("Hisar", "Hisar"),
        ("Karnal", "Karnal"),
        ("Rohtak", "Rohtak"),
        ("Sonipat", "Sonipat"),
        ("Yamunanagar", "Yamunanagar"),
        ("Panchkula", "Panchkula"),
    ],
    "Assam": [
        ("Kamrup Metropolitan", "Guwahati"),
        ("Dibrugarh", "Dibrugarh"),
        ("Jorhat", "Jorhat"),
        ("Silchar", "Silchar"),
        ("Tezpur", "Tezpur"),
        ("Nagaon", "Nagaon"),
        ("Tinsukia", "Tinsukia"),
        ("Bongaigaon", "Bongaigaon"),
    ],
    "Jharkhand": [
        ("Ranchi", "Ranchi"),
        ("East Singhbhum", "Jamshedpur"),
        ("Dhanbad", "Dhanbad"),
        ("Bokaro", "Bokaro"),
        ("Deoghar", "Deoghar"),
        ("Hazaribagh", "Hazaribagh"),
    ],
    "Chhattisgarh": [
        ("Raipur", "Raipur"),
        ("Durg", "Bhilai"),
        ("Bilaspur", "Bilaspur"),
        ("Korba", "Korba"),
        ("Raigarh", "Raigarh"),
        ("Rajnandgaon", "Rajnandgaon"),
    ],
    "Uttarakhand": [
        ("Dehradun", "Dehradun"),
        ("Haridwar", "Haridwar"),
        ("Nainital", "Haldwani"),
        ("Udham Singh Nagar", "Rudrapur"),
        ("Garhwal", "Rishikesh"),
    ],
    "Himachal Pradesh": [
        ("Shimla", "Shimla"),
        ("Kangra", "Dharamshala"),
        ("Solan", "Solan"),
        ("Mandi", "Mandi"),
        ("Kullu", "Manali"),
    ],
    "Goa": [
        ("North Goa", "Panaji"),
        ("North Goa", "Mapusa"),
        ("South Goa", "Margao"),
        ("South Goa", "Vasco da Gama"),
    ],
    "Jammu and Kashmir": [
        ("Srinagar", "Srinagar"),
        ("Jammu", "Jammu"),
        ("Anantnag", "Anantnag"),
        ("Baramulla", "Baramulla"),
    ],
    "Chandigarh": [("Chandigarh", "Chandigarh")],
    "Puducherry": [("Puducherry", "Puducherry"), ("Karaikal", "Karaikal")],
}


class LocationEngine:
    """Generates crawl locations and tracks geographic progress."""

    def __init__(self, country: str = "India") -> None:
        self.country = country

    def list_states(self) -> list[str]:
        return list(INDIA_LOCATIONS.keys())

    def resolve_locations(
        self,
        *,
        state: str | None = None,
        district: str | None = None,
        city: str | None = None,
        auto_crawl: bool = True,
    ) -> list[GeoLocation]:
        """Resolve target locations. If none specified and auto_crawl, return all."""
        if city:
            return [
                GeoLocation(
                    country=self.country,
                    state=state,
                    district=district,
                    city=city,
                )
            ]

        if state and not auto_crawl and not district:
            return [GeoLocation(country=self.country, state=state)]

        locations: list[GeoLocation] = []
        states = [state] if state else self.list_states()
        for st in states:
            entries = INDIA_LOCATIONS.get(st, [])
            for dist, cty in entries:
                if district and dist.lower() != district.lower():
                    continue
                if city and cty.lower() != city.lower():
                    continue
                locations.append(
                    GeoLocation(country=self.country, state=st, district=dist, city=cty)
                )
            # Always include state-level fallback search
            if not district and not city:
                locations.append(GeoLocation(country=self.country, state=st))

        if not locations:
            locations.append(GeoLocation(country=self.country, state=state, city=city))
        return locations

    def location_count(self) -> int:
        return sum(len(v) for v in INDIA_LOCATIONS.values()) + len(INDIA_LOCATIONS)
