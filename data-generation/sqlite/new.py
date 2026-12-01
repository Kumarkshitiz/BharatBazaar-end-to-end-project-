#!/usr/bin/env python3
"""
generate_data.py - simulator for an omnichannel Indian retailer ("Bharat Bazaar").

Writes ONE SQLite file (default: retail.db). The mock REST API will only read it.
Same --seed + same arguments => identical file, every time.

Usage:
    pip install faker
    python generate_data.py                       # 120 days, ~150k orders
    python generate_data.py --days 30 --scale 0.2 # quick smoke test
    python generate_data.py --scale 10            # stress / performance test

Conventions
    * Timestamps are stored in UTC ("2026-07-01T04:30:00Z"). The business runs on IST
      (UTC+05:30), so "business dates" (inventory snapshot_date, _truth_daily) are IST dates.
    * Mutable entities (customers, products, stores, orders, returns) are stored as
      VERSION rows: one row per change, with updated_at = when the change happened.
      The API will return the latest version with updated_at <= as_of.
    * Messiness is injected on purpose and logged in _dirt_log (answer key).
    * _truth_daily is computed from CLEAN values (answer key for reconciliation).
"""
import argparse
import json
import math
import os
import random
import re
import sqlite3
import time
from collections import defaultdict
from datetime import datetime, timedelta
from itertools import accumulate

from faker import Faker

IST = timedelta(hours=5, minutes=30)
DAY = timedelta(days=1)


def utc(ts):
    """naive IST datetime -> UTC ISO string."""
    return None if ts is None else (ts - IST).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------------------- reference data
CITIES = {  # city: (state, region, customer weight)
    "Mumbai": ("Maharashtra", "West", 14), "Delhi": ("Delhi", "North", 14),
    "Bengaluru": ("Karnataka", "South", 12), "Hyderabad": ("Telangana", "South", 8),
    "Pune": ("Maharashtra", "West", 8), "Chennai": ("Tamil Nadu", "South", 7),
    "Kolkata": ("West Bengal", "East", 7), "Ahmedabad": ("Gujarat", "West", 5),
    "Jaipur": ("Rajasthan", "North", 4), "Lucknow": ("Uttar Pradesh", "North", 4),
    "Indore": ("Madhya Pradesh", "West", 3), "Chandigarh": ("Chandigarh", "North", 3),
    "Nagpur": ("Maharashtra", "West", 2), "Kochi": ("Kerala", "South", 2),
}
STORE_PLAN = [("Mumbai", "mall"), ("Mumbai", "high-street"), ("Delhi", "mall"),
              ("Delhi", "high-street"), ("Bengaluru", "mall"), ("Bengaluru", "high-street"),
              ("Hyderabad", "mall"), ("Pune", "mall"), ("Chennai", "high-street"),
              ("Kolkata", "mall"), ("Ahmedabad", "high-street"), ("Jaipur", "outlet"),
              ("Lucknow", "outlet"), ("Indore", "outlet"), ("Chandigarh", "high-street")]
WAREHOUSES = [("W1", "Bhiwandi Distribution Centre", "Bhiwandi", "Maharashtra", "West"),
              ("W2", "Gurugram Distribution Centre", "Gurugram", "Haryana", "North")]
WH_OF_REGION = {"West": "W1", "South": "W1", "North": "W2", "East": "W2"}
WH_HOME_REGION = {"W1": "West", "W2": "North"}

VARIANTS = ["Value Pack", "Premium", "Family Pack", "Mini", "Classic", "Plus", "Deluxe", "Lite"]
CATEGORIES = {
    "Grocery": dict(n=70, price=(40, 700), cost=(0.80, 0.90), ret=0.005, on=0.8, st=1.6,
                    brands=["FreshNest", "GoldenHarvest", "DesiKitchen", "PureFarm", "MasalaMagic", "SunGrain"],
                    subs={"Staples": ["Atta 5kg", "Basmati Rice 5kg", "Refined Oil 1L", "Toor Dal 1kg", "Sugar 5kg", "Poha 500g"],
                          "Snacks": ["Namkeen Mix 400g", "Cream Biscuits", "Potato Chips 150g", "Roasted Makhana", "Cookies Pack"],
                          "Beverages": ["Tea 500g", "Instant Coffee 200g", "Mango Juice 1L", "Masala Chai Mix"],
                          "Dairy": ["Butter 500g", "Cheese Slices", "Paneer 200g", "Curd 400g", "Ghee 1L"]}),
    "Electronics": dict(n=45, price=(499, 69999), cost=(0.82, 0.92), ret=0.06, on=1.5, st=0.7,
                        brands=["VoltEdge", "NovaTech", "PixelWorks", "BoltAudio", "ZenGadgets"],
                        subs={"Mobile Accessories": ["Smartphone 128GB", "Fast Charger 33W", "Phone Case", "Power Bank 10000mAh"],
                              "Audio": ["Bluetooth Earbuds", "Wireless Headphones", "Soundbar", "Portable Speaker"],
                              "Appliances": ["Mixer Grinder", "Air Fryer", "Electric Kettle", "Steam Iron"],
                              "Computing": ["Wireless Mouse", "Keyboard", "USB Hub", "Laptop Stand"]}),
    "Apparel": dict(n=60, price=(299, 4999), cost=(0.45, 0.65), ret=0.14, on=1.4, st=1.0,
                    brands=["UrbanLoom", "StitchCraft", "DesiThread", "TrendNest", "CottonCo"],
                    subs={"Menswear": ["Cotton T-Shirt", "Slim Fit Jeans", "Formal Shirt", "Kurta"],
                          "Womenswear": ["Printed Kurti", "Palazzo Pants", "Cotton Saree", "Denim Jacket"],
                          "Kidswear": ["Cotton Tee", "Shorts Set", "Party Frock"],
                          "Footwear": ["Running Shoes", "Sandals", "Sneakers", "Formal Shoes"]}),
    "Home": dict(n=50, price=(199, 12999), cost=(0.55, 0.75), ret=0.05, on=1.0, st=0.9,
                 brands=["HomeHaven", "CozyNest", "KitchenKart", "LivWell"],
                 subs={"Kitchen": ["Non-stick Pan", "Pressure Cooker 5L", "Lunch Box Set", "Knife Set"],
                       "Bedding": ["Cotton Bedsheet", "Pillow Pair", "Comforter", "Mattress Protector"],
                       "Decor": ["Wall Clock", "Table Lamp", "Cushion Covers", "Photo Frame Set"],
                       "Cleaning": ["Floor Cleaner 1L", "Mop Set", "Detergent 2kg"]}),
    "Beauty": dict(n=45, price=(149, 2999), cost=(0.45, 0.65), ret=0.04, on=1.1, st=1.0,
                   brands=["GlowLeaf", "PureBloom", "VelvetSkin", "HerbaCare"],
                   subs={"Skincare": ["Face Wash", "Moisturiser 100ml", "Sunscreen SPF50", "Serum 30ml"],
                         "Haircare": ["Shampoo 340ml", "Hair Oil 200ml", "Conditioner", "Hair Mask"],
                         "Makeup": ["Lipstick", "Kajal", "Compact Powder", "Foundation"],
                         "Personal Care": ["Body Lotion", "Deodorant", "Soap Pack", "Beard Oil"]}),
    "Toys": dict(n=30, price=(199, 3999), cost=(0.50, 0.70), ret=0.04, on=0.7, st=0.6,
                 brands=["PlayPixel", "TinyTown", "BrightBlocks", "FunFactory"],
                 subs={"Learning": ["Alphabet Puzzle", "Building Blocks", "Science Kit", "Board Game"],
                       "Outdoor": ["Cricket Set", "Skipping Rope", "Frisbee", "Badminton Set"],
                       "Soft Toys": ["Teddy Bear", "Plush Elephant", "Stuffed Panda"]}),
}
REASONS = {"Grocery": ["damaged", "expired", "wrong_item"],
           "Electronics": ["defective", "not_as_described", "changed_mind", "damaged"],
           "Apparel": ["size_issue", "not_as_described", "changed_mind", "damaged"],
           "Home": ["damaged", "not_as_described", "changed_mind"],
           "Beauty": ["allergic_reaction", "not_as_described", "damaged"],
           "Toys": ["damaged", "defective", "changed_mind"]}

# hour-of-day weights (IST), 24 values each
ONLINE_H = [1, 1, .5, .5, .5, 1, 2, 3, 4, 5, 5, 5, 5, 5, 5, 5, 5, 6, 7, 8, 10, 11, 10, 6]
STORE_H = [0] * 10 + [2, 3, 4, 4, 3, 3, 4, 5, 6, 8, 9, 6] + [1, 0]
assert len(ONLINE_H) == 24 and len(STORE_H) == 24
DOW_ONLINE = [.92, .92, .95, .98, 1.05, 1.12, 1.10]   # Mon..Sun
DOW_STORE = [.85, .85, .90, .95, 1.10, 1.35, 1.30]

# (name, (month, day) start, (month, day) end, online mult, store mult, category boosts)
SALES = [("Independence Day Sale", (8, 13), (8, 16), 1.6, 1.3, {"Apparel": 2.0, "Electronics": 1.6, "Home": 1.3}),
         ("Festive Sale", (10, 1), (10, 7), 2.0, 1.5, {"Electronics": 2.0, "Apparel": 1.8, "Home": 1.5, "Beauty": 1.3})]

PAY_ONLINE = (["UPI", "card", "COD", "wallet", "netbanking"], [48, 22, 18, 7, 5])
PAY_STORE = (["UPI", "card", "cash", "wallet"], [50, 30, 18, 2])
PARTNERS = ["BlueExpress", "SwiftShip", "IndiaConnect", "DeliverNow"]

TABLES = {
    "warehouses": ["warehouse_id", "name", "city", "state", "region", "opened_date", "created_at", "updated_at"],
    "stores": ["store_id", "store_name", "city", "state", "region", "store_type", "warehouse_id",
               "opened_date", "manager_name", "created_at", "updated_at"],
    "customers": ["customer_id", "first_name", "last_name", "email", "phone", "city", "state", "segment",
                  "signup_date", "preferred_channel", "loyalty_tier", "is_deleted", "created_at", "updated_at"],
    "products": ["product_id", "sku", "product_name", "category", "subcategory", "brand", "unit_price",
                 "unit_cost", "is_active", "created_at", "updated_at"],
    "orders": ["order_id", "customer_id", "channel", "store_id", "order_ts", "status", "status_updated_ts",
               "shipped_ts", "delivered_ts", "payment_method", "discount_total", "order_total", "shipping_fee",
               "delivery_partner", "created_at", "updated_at"],
    "order_lines": ["order_id", "line_no", "product_id", "quantity", "unit_price", "line_discount",
                    "line_total", "created_at", "updated_at"],
    "returns": ["return_id", "order_id", "line_no", "product_id", "quantity", "return_ts", "reason_code",
                "refund_amount", "return_status", "created_at", "updated_at"],
    "inventory": ["location_id", "location_type", "product_id", "snapshot_date", "on_hand_qty",
                  "reserved_qty", "reorder_level", "created_at", "updated_at"],
}
CI = {t: {c: i for i, c in enumerate(cols)} for t, cols in TABLES.items()}


class Sim:
    def __init__(self, a):
        self.a = a
        self.rng = random.Random(a.seed)
        Faker.seed(a.seed)
        self.fake = Faker("en_IN")
        self.start = datetime.strptime(a.start_date, "%Y-%m-%d")  # IST midnight
        self.D = a.days
        self.end = self.start + self.D * DAY
        D = self.D
        self.drift = {"loyalty_tier": self.start + int(D * .50) * DAY,
                      "delivery_partner": self.start + int(D * .625) * DAY,
                      "email_optional": self.start + int(D * .667) * DAY,
                      "unit_price_string": self.start + int(D * .75) * DAY}
        self.rows = {t: [] for t in TABLES}
        self.dirt = []
        self.customers = []
        self.cust_seq = self.order_seq = self.return_seq = 0
        self.stockout_lines = self.partial_lines = self.dropped_orders = 0
        self.onhand, self.reserved, self.reorder, self.target = {}, {}, {}, {}
        self.open_keys, self.arrivals = set(), defaultdict(list)
        self.ev_ship, self.ev_cancel = defaultdict(list), defaultdict(list)
        n = D
        self.truth = {k: [0] * n for k in ("orders", "online", "store", "cancelled", "net", "disc",
                                           "cogs", "units", "ret_req", "refunds")}
        self.cust_events = defaultdict(list)   # day -> [("move"|"delete", customer)]
        self.prod_events = defaultdict(list)   # day -> [(kind, product, payload)]

    # ------------------------------------------------------------------ helpers
    def log_dirt(self, entity, key, issue, ts=None):
        self.dirt.append((entity, str(key), issue, utc(ts) if ts else None))

    def sale_info(self, day0):
        """-> (online_mult, store_mult, category boosts, is_sale)"""
        for name, (m1, d1), (m2, d2), mo, ms, boosts in SALES:
            s = datetime(day0.year, m1, d1)
            e = datetime(day0.year, m2, d2)
            if s <= day0 <= e:
                return mo, ms, boosts, True
        return 1.0, 1.0, {}, False

    def pick_city(self):
        names = list(CITIES)
        return self.rng.choices(names, [CITIES[c][2] for c in names])[0]

    # ------------------------------------------------------------------ reference tables
    def build_reference(self):
        rng = self.rng
        for wid, name, city, state, region in WAREHOUSES:
            ts = self.start - 2000 * DAY
            self.rows["warehouses"].append([wid, name, city, state, region, "2018-04-01", utc(ts), utc(self.start)])
        self.stores = []
        for i, (city, stype) in enumerate(STORE_PLAN, 1):
            state, region, _ = CITIES[city]
            s = dict(id=f"S{i:02d}", city=city, type=stype, wh=WH_OF_REGION[region],
                     w=rng.uniform(.8, 1.2) * {"mall": 1.5, "high-street": 1.0, "outlet": .6}[stype],
                     manager=self.fake.name())
            opened = self.start - rng.randint(200, 2000) * DAY
            s["created"] = opened
            self.stores.append(s)
            self.rows["stores"].append([s["id"], f"Bharat Bazaar {city} {stype.title()}", city, state, region,
                                        stype, s["wh"], opened.strftime("%Y-%m-%d"), s["manager"],
                                        utc(opened), utc(self.start)])
        # a few manager changes (versions)
        for s in rng.sample(self.stores, 3):
            d = rng.randint(max(1, self.D // 6), max(2, self.D - 2))
            ts = self.start + d * DAY + timedelta(hours=rng.uniform(9, 18))
            if ts < self.end:
                row = [r for r in self.rows["stores"] if r[0] == s["id"]][0][:]
                row[CI["stores"]["manager_name"]] = self.fake.name()
                row[-1] = utc(ts)
                self.rows["stores"].append(row)
        self.make_products()

    def make_products(self):
        rng = self.rng
        self.prods, names, n = [], set(), 0
        for cat, spec in CATEGORIES.items():
            for _ in range(spec["n"]):
                sub = rng.choice(list(spec["subs"]))
                brand, noun = rng.choice(spec["brands"]), rng.choice(spec["subs"][sub])
                name, tries = f"{brand} {noun}", 0
                while name in names:
                    tries += 1
                    name = f"{brand} {noun} {rng.choice(VARIANTS)}" + (f" #{n}" if tries > 20 else "")
                names.add(name)
                lo, hi = spec["price"]
                price = math.exp(rng.uniform(math.log(lo), math.log(hi)))
                price = max(lo, round(price / 10) * 10 - 1) if price >= 100 else round(price)
                n += 1
                self.prods.append(dict(id=f"P{n:04d}", sku=f"SKU-{10000 + n}", name=name, cat=cat, sub=sub,
                                       brand=brand, price=float(price),
                                       cost=round(price * rng.uniform(*spec["cost"]), 2), active=True,
                                       created=self.start - rng.randint(60, 1000) * DAY))
        ranks = list(range(len(self.prods)))
        rng.shuffle(ranks)
        for p, r in zip(self.prods, ranks):
            p["pop"] = 1.0 / ((r + 4) ** 0.85)
        self.pidx = list(range(len(self.prods)))
        for p in self.prods:
            self.emit_product(p, self.start)
        # scheduled changes
        lo, hi = max(1, self.D // 12), max(2, self.D - 3)
        for p in self.prods:
            r = rng.random()
            k = 1 if r < .14 else 2 if r < .17 else 0
            for d in sorted(rng.sample(range(lo, hi), min(k, hi - lo))):
                f = rng.uniform(.85, 1.15)
                newp = max(9.0, round(p["price"] * f / 10) * 10 - 1) if p["price"] >= 100 else max(9.0, round(p["price"] * f))
                newc = round(p["cost"] * rng.uniform(.97, 1.05), 2) if rng.random() < .4 else p["cost"]
                self.prod_events[d].append(("price", p, (newp, newc)))
            if rng.random() < .015:
                subs = [s for s in CATEGORIES[p["cat"]]["subs"] if s != p["sub"]]
                self.prod_events[rng.randint(lo, hi)].append(("reclass", p, rng.choice(subs)))
            if rng.random() < .03:
                self.prod_events[rng.randint(max(2, self.D // 6), max(3, self.D - self.D // 12))].append(("stop", p, None))

    def emit_product(self, p, ts):
        name = p["name"]
        if self.rng.random() < .01:
            name = name + "  "
            self.log_dirt("products", p["id"], "trailing_whitespace_in_name", ts)
        self.rows["products"].append([p["id"], p["sku"], name, p["cat"], p["sub"], p["brand"], p["price"],
                                      p["cost"], 1 if p["active"] else 0, utc(p["created"]), utc(ts)])

    # ------------------------------------------------------------------ customers
    def new_customer(self, signup_ts, pre_existing, day):
        rng, fake = self.rng, self.fake
        self.cust_seq += 1
        city = self.pick_city()
        first, last = fake.first_name(), fake.last_name()
        clean = lambda s: re.sub(r"[^a-z]", "", s.lower())
        email = f"{clean(first)}.{clean(last)}{rng.randint(1, 999)}@{rng.choice(['gmail.com', 'yahoo.in', 'outlook.com', 'rediffmail.com'])}"
        if not pre_existing and signup_ts >= self.drift["email_optional"] and rng.random() < .25:
            email = None   # nullability drift: email becomes optional
        if pre_existing:
            seg = "new" if (self.start - signup_ts).days < 60 else rng.choices(["regular", "premium"], [82, 18])[0]
        else:
            seg = "new"
        c = dict(id=f"C{self.cust_seq:06d}", first=first, last=last, email=email,
                 phone=f"+91{rng.randint(6000000000, 9999999999)}", city=city, segment=seg, signup=signup_ts,
                 pref=rng.choices(["online", "store", "both"], [50, 30, 20])[0],
                 w=min(rng.paretovariate(1.2), 150.0), orders=0, spend=0.0, deleted=False,
                 visible=self.start if pre_existing else signup_ts, stop_day=10 ** 9)
        churn_p = .25 if pre_existing else .20
        if rng.random() < churn_p:
            stop_start = day if pre_existing else min(day + 14, day + self.D)
            c["stop_day"] = rng.randint(stop_start, day + self.D)
        if rng.random() < .003:
            dd = rng.randint(day + 3, day + self.D)
            self.cust_events[dd].append(("delete", c))
            c["stop_day"] = min(c["stop_day"], dd)
        if rng.random() < .03:
            self.cust_events[rng.randint(day + 1, day + self.D)].append(("move", c))
        if not pre_existing and rng.random() < .03:
            c["visible"] = signup_ts + timedelta(days=rng.uniform(1, 3))   # late-arriving dimension
        self.customers.append(c)
        self.emit_customer(c, c["visible"], first=True)
        return c

    def loyalty(self, c, ts):
        if ts < self.drift["loyalty_tier"]:
            return None
        return {"new": "bronze", "regular": "silver", "premium": "gold"}[c["segment"]]

    def emit_customer(self, c, ts, first=False):
        upd = ts if first else max(ts, c["visible"] + timedelta(seconds=1))
        if upd >= self.end:
            return
        email, city, seg = c["email"], c["city"], c["segment"]
        fn, ln, ph = c["first"], c["last"], c["phone"]
        if c["deleted"]:
            fn = ln = email = ph = None
        else:
            r = self.rng.random()
            if r < .01:
                email = email.replace("@", "#") if email else email
                self.log_dirt("customers", c["id"], "malformed_email", upd)
            elif r < .03 and email:
                email = None
                self.log_dirt("customers", c["id"], "null_email", upd)
            if self.rng.random() < .015:
                city = self.rng.choice([city.lower(), city.upper(), city + " "])
                self.log_dirt("customers", c["id"], "city_format_inconsistent", upd)
            if self.rng.random() < .01:
                seg = self.rng.choice([seg.upper(), seg.title()])
                self.log_dirt("customers", c["id"], "segment_case_inconsistent", upd)
        self.rows["customers"].append([c["id"], fn, ln, email, ph, city, CITIES[c["city"]][0], seg,
                                       c["signup"].strftime("%Y-%m-%d"), c["pref"], self.loyalty(c, upd),
                                       1 if c["deleted"] else 0, utc(c["signup"]), utc(upd)])

    # ------------------------------------------------------------------ inventory setup
    def build_inventory(self):
        rng, D = self.rng, self.D
        sc = self.a.scale
        tot_pop = sum(p["pop"] for p in self.prods)
        online_units = 560 * sc * 1.12 * 2.2 * 1.4
        store_units = 520 * sc * 1.12 * 2.2 * 1.4
        ranked = sorted(range(len(self.prods)), key=lambda i: -self.prods[i]["pop"])
        top = set(ranked[:60])
        for s in self.stores:
            s["assort"] = {i for i in self.pidx if i in top or rng.random() < .5}
        total_sw = sum(s["w"] for s in self.stores)
        for wid, *_ in WAREHOUSES:
            for i, p in enumerate(self.prods):
                share = p["pop"] * CATEGORIES[p["cat"]]["on"]
                dem = share / sum(q["pop"] * CATEGORIES[q["cat"]]["on"] for q in self.prods[:0] or self.prods) * online_units / 2
                key = (wid, p["id"])
                self.target[key] = max(20, math.ceil(dem * 14))
                self.reorder[key] = max(8, math.ceil(dem * 7))
                self.onhand[key] = int(self.target[key] * rng.uniform(.7, 1.0))
                self.reserved[key] = 0
        for s in self.stores:
            ws = sum(self.prods[i]["pop"] * CATEGORIES[self.prods[i]["cat"]]["st"] for i in s["assort"])
            for i in s["assort"]:
                p = self.prods[i]
                dem = p["pop"] * CATEGORIES[p["cat"]]["st"] / ws * store_units * s["w"] / total_sw
                key = (s["id"], p["id"])
                self.target[key] = max(6, math.ceil(dem * 7))
                self.reorder[key] = max(3, math.ceil(dem * 3))
                self.onhand[key] = int(self.target[key] * rng.uniform(.6, 1.0))
                self.reserved[key] = 0
        self.loc_type = {w[0]: "warehouse" for w in WAREHOUSES}
        self.loc_type.update({s["id"]: "store" for s in self.stores})
        self.store_by_id = {s["id"]: s for s in self.stores}

    # ------------------------------------------------------------------ daily loop
    def run(self):
        self.build_reference()
        self.build_inventory()
        rng = self.rng
        n0 = int(14000 * self.a.scale)
        for _ in range(n0):
            self.new_customer(self.start - timedelta(days=rng.uniform(1, 730)), True, 0)
        for d in range(self.D):
            day0 = self.start + d * DAY
            self.begin_day(d, day0)
            self.gen_orders(d, day0)
            self.end_day(d, day0)
            if (d + 1) % 20 == 0 or d == self.D - 1:
                print(f"  simulated day {d + 1}/{self.D}  orders so far: {self.order_seq:,}", flush=True)

    def begin_day(self, d, day0):
        rng = self.rng
        for kind, p, payload in self.prod_events.pop(d, []):
            ts = day0 + timedelta(hours=rng.uniform(0, 6))
            if kind == "price":
                p["price"], p["cost"] = payload
            elif kind == "reclass":
                p["sub"] = payload
            elif kind == "stop":
                p["active"] = False
            self.emit_product(p, ts)
        for kind, c in self.cust_events.pop(d, []):
            ts = day0 + timedelta(hours=rng.uniform(8, 22))
            if kind == "move":
                c["city"] = self.pick_city()
            else:
                c["deleted"] = True
            self.emit_customer(c, ts)
        mo, ms, boosts, is_sale = self.sale_info(day0)
        n_new = int(50 * self.a.scale * (1.4 if is_sale else 1.0) * rng.uniform(.8, 1.2))
        self.fresh = []
        for _ in range(n_new):
            ts = day0 + timedelta(seconds=rng.uniform(8 * 3600, 23.5 * 3600))
            c = self.new_customer(ts, False, d)
            self.fresh.append(c)
        for key, qty in self.arrivals.pop(d, []):
            self.onhand[key] += qty
            self.open_keys.discard(key)

    # ------------------------------------------------------------------ orders
    def gen_orders(self, d, day0):
        rng = self.rng
        sc = self.a.scale
        mo, ms, boosts, is_sale = self.sale_info(day0)
        growth = 1 + .25 * d / max(1, self.D - 1)
        payday = 1.1 if (day0.day <= 5) else 1.0
        dow = day0.weekday()
        n_on = int(560 * sc * growth * DOW_ONLINE[dow] * mo * payday * rng.gauss(1, .05))
        n_st = int(520 * sc * growth * DOW_STORE[dow] * ms * payday * rng.gauss(1, .05))
        items = []
        for ch, n, hw in (("online", n_on, ONLINE_H), ("store", n_st, STORE_H)):
            hrs = rng.choices(range(24), hw, k=n)
            for h in hrs:
                items.append((day0 + timedelta(hours=h, seconds=rng.randint(0, 3599)), ch, None))
        for c in self.fresh:   # first orders of today's new customers
            if c["visible"] > c["signup"] or rng.random() < .7:
                ts = c["signup"] + timedelta(minutes=rng.uniform(5, 90))
                if ts < day0 + DAY:
                    items.append((ts, "online" if rng.random() < .8 else "store", c))
        items.sort(key=lambda x: x[0])

        pool = [c for c in self.customers if c["stop_day"] > d and c["signup"] < day0]
        cum_on = list(accumulate(c["w"] * (1.0 if c["pref"] != "store" else .25) for c in pool))
        cum_st = list(accumulate(c["w"] * (1.0 if c["pref"] != "online" else .25) for c in pool))
        by_city = defaultdict(list)
        for c in pool:
            by_city[c["city"]].append(c)
        city_pool = {k: (v, list(accumulate(x["w"] for x in v))) for k, v in by_city.items()}

        base = [p["pop"] * boosts.get(p["cat"], 1.0) * (1 if p["active"] else 0) for p in self.prods]
        cum_online = list(accumulate(b * CATEGORIES[p["cat"]]["on"] for b, p in zip(base, self.prods)))
        cum_store = {}
        for s in self.stores:
            cum_store[s["id"]] = list(accumulate(b * CATEGORIES[p["cat"]]["st"] * (1 if i in s["assort"] else 0)
                                                 for i, (b, p) in enumerate(zip(base, self.prods))))
        swts = [s["w"] for s in self.stores]
        t = self.truth

        for ts, ch, forced in items:
            if ch == "online":
                cust = forced or rng.choices(pool, cum_weights=cum_on)[0]
                region = CITIES[cust["city"]][1]
                loc, store = WH_OF_REGION[region], None
                cum = cum_online
            else:
                store = rng.choices(self.stores, swts)[0]
                loc = store["id"]
                cum = cum_store[loc]
                if forced:
                    cust = forced
                elif rng.random() < .65:
                    if rng.random() < .75 and store["city"] in city_pool:
                        lst, cw = city_pool[store["city"]]
                        cust = rng.choices(lst, cum_weights=cw)[0]
                    else:
                        cust = rng.choices(pool, cum_weights=cum_st)[0]
                else:
                    cust = None      # walk-in, anonymous
            lines = self.pick_lines(loc, ch, cum, boosts)
            if not lines:
                self.dropped_orders += 1
                continue
            self.order_seq += 1
            oid = f"O{self.order_seq:08d}"
            line_rows, subtotal, disc, cogs, units = [], 0.0, 0.0, 0.0, 0
            for ln, (i, qty, pct) in enumerate(lines, 1):
                p = self.prods[i]
                ld = round(qty * p["price"] * pct / 100, 2)
                lt = round(qty * p["price"] - ld, 2)
                line_rows.append([oid, ln, p["id"], qty, p["price"], ld, lt, utc(ts), utc(ts)])
                subtotal += lt; disc += ld; cogs += qty * p["cost"]; units += qty
            ship_fee = 49.0 if (ch == "online" and subtotal < 499) else 0.0
            total = round(subtotal + ship_fee, 2)
            disc = round(disc, 2)
            pay = rng.choices(*(PAY_ONLINE if ch == "online" else PAY_STORE))[0]

            # lifecycle
            cancelled = False
            cancel_ts = None
            if ch == "online":
                dm = 1.3 if is_sale else 1.0
                packed = ts + timedelta(hours=rng.uniform(1, 8) * dm)
                shipped = packed + timedelta(hours=rng.uniform(3, 20) * dm)
                near = CITIES[cust["city"]][1] == WH_HOME_REGION[loc]
                dur = rng.triangular(1, 4, 2) if near else rng.triangular(2, 8, 4)
                delivered = shipped + max(timedelta(hours=6), timedelta(days=dur * dm))
                if rng.random() < (.06 if pay == "COD" else .025):
                    cancelled = True
                    cancel_ts = ts + (packed - ts) * rng.uniform(.1, .95)
                versions = [("placed", ts, None, None)]
                if cancelled:
                    versions.append(("cancelled", cancel_ts, None, None))
                else:
                    versions += [("packed", packed, None, None), ("shipped", shipped, shipped, None),
                                 ("delivered", delivered, shipped, delivered)]
            else:
                shipped = delivered = ts
                versions = [("delivered", ts, ts, ts)]
            partner = rng.choice(PARTNERS) if ch == "online" else None
            for status, vts, sh, dl in versions:
                if vts >= self.end:
                    break
                self.rows["orders"].append([oid, cust["id"] if cust else None, ch, store["id"] if store else None,
                                            utc(ts), status, utc(vts), utc(sh), utc(dl), pay, disc, total,
                                            ship_fee, partner if (sh and vts >= self.drift["delivery_partner"]) else None,
                                            utc(ts), utc(vts)])
            self.rows["order_lines"].extend(line_rows)

            # inventory side effects
            for (i, qty, _), lr in zip(lines, line_rows):
                key = (loc, self.prods[i]["id"])
                if ch == "store":
                    self.onhand[key] -= qty
                else:
                    self.reserved[key] += qty
                    if cancelled:
                        if cancel_ts < self.end:
                            self.ev_cancel[int((cancel_ts - self.start) / DAY)].append((key, qty))
                    elif shipped < self.end:
                        self.ev_ship[int((shipped - self.start) / DAY)].append((key, qty))

            # truth (clean values, by IST business date of order_ts)
            cancelled_final = cancelled and cancel_ts < self.end
            t["orders"][d] += 1
            t["online" if ch == "online" else "store"][d] += 1
            if cancelled_final:
                t["cancelled"][d] += 1
            else:
                t["net"][d] += subtotal; t["disc"][d] += disc; t["cogs"][d] += cogs; t["units"][d] += units

            # customer state
            if cust:
                if not cancelled_final:
                    cust["orders"] += 1
                    cust["spend"] += subtotal
                ns = None
                if cust["segment"] == "new" and cust["orders"] >= 2:
                    ns = "regular"
                elif cust["segment"] == "regular" and cust["spend"] >= 60000:
                    ns = "premium"
                if ns:
                    cust["segment"] = ns
                    self.emit_customer(cust, ts + timedelta(minutes=3))

            # returns
            if ch == "store" or not cancelled:
                self.gen_returns(oid, ch, line_rows, lines, delivered, is_sale)

    def pick_lines(self, loc, ch, cum, boosts):
        rng = self.rng
        nl = rng.choices([1, 2, 3, 4, 5, 6, 7, 8], [42, 28, 15, 8, 3.5, 1.7, 1, .8])[0]
        cands = rng.choices(self.pidx, cum_weights=cum, k=nl * 3)
        chosen, out = set(), []
        for i in cands:
            if len(out) >= nl:
                break
            if i in chosen:
                continue
            p = self.prods[i]
            key = (loc, p["id"])
            avail = self.onhand[key] - self.reserved[key]
            if avail <= 0:
                self.stockout_lines += 1
                continue
            if p["cat"] == "Grocery":
                qty = rng.choices([1, 2, 3, 4, 5], [50, 25, 12, 8, 5])[0]
            elif p["cat"] == "Electronics":
                qty = rng.choices([1, 2, 3], [92, 7, 1])[0]
            else:
                qty = rng.choices([1, 2, 3], [78, 17, 5])[0]
            if qty > avail:
                qty = avail
                self.partial_lines += 1
            if p["cat"] in boosts and rng.random() < .7:
                pct = rng.choice([10, 15, 20, 25, 30])
            elif rng.random() < .12:
                pct = rng.choice([5, 10])
            else:
                pct = 0
            chosen.add(i)
            out.append((i, qty, pct))
        return out

    def gen_returns(self, oid, ch, line_rows, lines, delivered, is_sale):
        rng = self.rng
        if delivered >= self.end:
            return
        for lr, (i, qty, _) in zip(line_rows, lines):
            p = self.prods[i]
            rate = CATEGORIES[p["cat"]]["ret"] * (1.3 if ch == "online" else .6) * (1.2 if is_sale else 1.0)
            if rng.random() >= rate:
                continue
            rq = qty if rng.random() < .8 else rng.randint(1, qty)
            rts = delivered + timedelta(days=rng.triangular(2, 30, 6))
            if rts >= self.end:
                continue
            reason = rng.choice(REASONS[p["cat"]])
            self.return_seq += 1
            rid = f"R{self.return_seq:07d}"
            if rng.random() < .01:
                reason = None
                self.log_dirt("returns", rid, "null_reason_code", rts)
            appr = rts + timedelta(hours=rng.uniform(6, 48))
            rejected = rng.random() < .06
            refund = 0.0 if rejected else round(lr[6] / qty * rq * (.95 if reason == "changed_mind" else 1.0), 2)
            refunded = appr + timedelta(days=rng.uniform(1, 5))
            seq = [("requested", rts, None)]
            seq.append(("rejected", appr, 0.0) if rejected else ("approved", appr, refund))
            if not rejected:
                seq.append(("refunded", refunded, refund))
            for status, vts, ref in seq:
                if vts >= self.end:
                    break
                self.rows["returns"].append([rid, oid, lr[1], p["id"], rq, utc(rts), reason, ref, status,
                                             utc(rts), utc(vts)])
            dd = int((rts - self.start) / DAY)
            self.truth["ret_req"][dd] += 1
            if not rejected and refunded < self.end:
                self.truth["refunds"][int((refunded - self.start) / DAY)] += refund

    # ------------------------------------------------------------------ end of day
    def end_day(self, d, day0):
        rng = self.rng
        for key, qty in self.ev_ship.pop(d, []):
            self.onhand[key] -= qty
            self.reserved[key] -= qty
        for key, qty in self.ev_cancel.pop(d, []):
            self.reserved[key] -= qty
        # replenishment
        for key in self.onhand:
            if key in self.open_keys or self.onhand[key] > self.reorder[key]:
                continue
            loc, pid = key
            need = self.target[key] - self.onhand[key]
            if loc.startswith("W"):
                lead = rng.randint(4, 9) + (5 if rng.random() < .04 else 0)
                self.arrivals[d + lead].append((key, int(need * rng.uniform(.95, 1.1))))
                self.open_keys.add(key)
            else:
                wkey = (self.store_by_id[loc]["wh"], pid)
                send = min(need, self.onhand[wkey] - self.reserved[wkey])
                if send >= 1:
                    self.onhand[wkey] -= send
                    self.arrivals[d + 2].append((key, send))
                    self.open_keys.add(key)
        # snapshot
        sd = day0.strftime("%Y-%m-%d")
        upd = utc(day0 + timedelta(hours=23, minutes=59))
        inv = self.rows["inventory"]
        for key, oh in self.onhand.items():
            inv.append([key[0], self.loc_type[key[0]], key[1], sd, oh, self.reserved[key],
                        self.reorder[key], upd, upd])

    # ------------------------------------------------------------------ messiness
    def inject_dirt(self):
        rng = self.rng
        orders, lines = self.rows["orders"], self.rows["order_lines"]
        oi, li = CI["orders"], CI["order_lines"]
        n = len(orders)
        for i in rng.sample(range(n), int(n * .004)):      # exact duplicate version rows
            orders.append(orders[i][:])
            self.log_dirt("orders", orders[i][0], "duplicate_row")
        for i in rng.sample(range(n), int(n * .0005)):
            orders[i][oi["order_total"]] = rng.choice(["N/A", "", "NaN"])
            self.log_dirt("orders", orders[i][0], "malformed_order_total")
        online = [i for i in range(n) if orders[i][oi["channel"]] == "online"]
        for i in rng.sample(online, int(len(online) * .001)):
            orders[i][oi["customer_id"]] = None
            self.log_dirt("orders", orders[i][0], "null_customer_id_online")
        m = len(lines)
        for i in rng.sample(range(m), int(m * .0005)):
            lines[i][li["quantity"]] = -abs(lines[i][li["quantity"]])
            self.log_dirt("order_lines", f"{lines[i][0]}/{lines[i][1]}", "negative_quantity")
        for i in rng.sample(range(m), int(m * .0003)):
            lines[i][li["quantity"]] = 0
            self.log_dirt("order_lines", f"{lines[i][0]}/{lines[i][1]}", "zero_quantity")
        for i in rng.sample(range(m), int(m * .002)):      # duplicated line inside an order
            lines.append(lines[i][:])
            self.log_dirt("order_lines", f"{lines[i][0]}/{lines[i][1]}", "duplicate_line")

    # ------------------------------------------------------------------ write
    def write(self, path):
        if os.path.exists(path):
            os.remove(path)
        con = sqlite3.connect(path)
        cur = con.cursor()
        for t, cols in TABLES.items():
            cur.execute(f"CREATE TABLE {t} (row_id INTEGER PRIMARY KEY AUTOINCREMENT, {', '.join(cols)})")
            rows = sorted(self.rows[t], key=lambda r: r[-1])    # by updated_at
            cur.executemany(f"INSERT INTO {t} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})", rows)
        keys = {"warehouses": "warehouse_id", "stores": "store_id", "customers": "customer_id",
                "products": "product_id", "orders": "order_id", "order_lines": "order_id",
                "returns": "return_id", "inventory": "snapshot_date"}
        for t, k in keys.items():
            cur.execute(f"CREATE INDEX idx_{t}_upd ON {t}(updated_at)")
            cur.execute(f"CREATE INDEX idx_{t}_key ON {t}({k})")
        cur.execute("CREATE TABLE _dirt_log (entity, record_key, issue, updated_at)")
        cur.executemany("INSERT INTO _dirt_log VALUES (?,?,?,?)", self.dirt)
        cur.execute("""CREATE TABLE _truth_daily (business_date, orders_placed, online_orders, store_orders,
                       orders_cancelled, net_sales, discount_total, cogs, units_sold, returns_requested, refunds_paid)""")
        t = self.truth
        for d in range(self.D):
            cur.execute("INSERT INTO _truth_daily VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        ((self.start + d * DAY).strftime("%Y-%m-%d"), t["orders"][d], t["online"][d], t["store"][d],
                         t["cancelled"][d], round(t["net"][d], 2), round(t["disc"][d], 2), round(t["cogs"][d], 2),
                         t["units"][d], t["ret_req"][d], round(t["refunds"][d], 2)))
        cur.execute("CREATE TABLE _meta (key, value)")
        meta = {"seed": self.a.seed, "scale": self.a.scale, "days": self.D, "tz": "IST (UTC+05:30)",
                "sim_start_ist": self.start.strftime("%Y-%m-%d"), "sim_end_utc": utc(self.end),
                "timestamps": "UTC ISO-8601; business dates (snapshot_date, _truth_daily) are IST",
                "truth_net_sales": "sum(line_total) of orders not cancelled by sim end, by IST order date; excludes shipping_fee",
                "version_rows": "customers, products, stores, orders, returns store one row per change; "
                                "API returns latest version with updated_at <= as_of"}
        cur.executemany("INSERT INTO _meta VALUES (?,?)", [(k, json.dumps(v)) for k, v in meta.items()])
        cur.execute("CREATE TABLE _drift_events (entity, change_type, field, effective_from_utc, description)")
        dr = self.drift
        cur.executemany("INSERT INTO _drift_events VALUES (?,?,?,?,?)", [
            ("customers", "new_column", "loyalty_tier", utc(dr["loyalty_tier"]),
             "NULL before this date = key absent; present after"),
            ("orders", "new_column", "delivery_partner", utc(dr["delivery_partner"]),
             "present on shipped/delivered versions after this date"),
            ("customers", "nullability_change", "email", utc(dr["email_optional"]),
             "email becomes optional; ~25% of new signups have none"),
            ("products", "type_change", "unit_price", utc(dr["unit_price_string"]),
             "API should serialise unit_price as a STRING (e.g. '499.00') from this date")])
        cur.execute("CREATE TABLE _sim_events (name, start_date, end_date, online_mult, store_mult)")
        for name, (m1, d1), (m2, d2), mo, ms, _ in SALES:
            cur.execute("INSERT INTO _sim_events VALUES (?,?,?,?,?)",
                        (name, datetime(self.start.year, m1, d1).strftime("%Y-%m-%d"),
                         datetime(self.start.year, m2, d2).strftime("%Y-%m-%d"), mo, ms))
        con.commit()
        con.close()


def summary(path, secs):
    con = sqlite3.connect(path)
    q = lambda s: con.execute(s).fetchone()[0]
    out = {t: q(f"SELECT COUNT(*) FROM {t}") for t in TABLES}
    out["distinct_customers"] = q("SELECT COUNT(DISTINCT customer_id) FROM customers")
    out["distinct_orders"] = q("SELECT COUNT(DISTINCT order_id) FROM orders")
    out["distinct_returns"] = q("SELECT COUNT(DISTINCT return_id) FROM returns")
    out["avg_orders_per_day"] = round(q("SELECT AVG(orders_placed) FROM _truth_daily"))
    out["truth_net_sales_inr"] = q("SELECT ROUND(SUM(net_sales)) FROM _truth_daily")
    out["dirt_rows_logged"] = q("SELECT COUNT(*) FROM _dirt_log")
    out["db_size_mb"] = round(os.path.getsize(path) / 1e6, 1)
    out["generation_seconds"] = round(secs)
    con.close()
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--days", type=int, default=120)
    ap.add_argument("--start-date", default="2026-07-01", help="IST date, YYYY-MM-DD")
    ap.add_argument("--scale", type=float, default=1.0, help="multiplies customers and order volume")
    ap.add_argument("--out", default="retail.db")
    a = ap.parse_args()
    t0 = time.time()
    print(f"Simulating {a.days} days from {a.start_date} (seed={a.seed}, scale={a.scale}) ...")
    sim = Sim(a)
    sim.run()
    print("Injecting messiness ...")
    sim.inject_dirt()
    print(f"Writing {a.out} ...")
    sim.write(a.out)
    s = summary(a.out, time.time() - t0)
    s.update(stockout_lines=sim.stockout_lines, partial_lines=sim.partial_lines, dropped_orders=sim.dropped_orders)
    print(json.dumps(s, indent=2))
    with open("generation_summary.json", "w") as f:
        json.dump(s, f, indent=2)
    print("Done. Keep generation_summary.json - it is your reconciliation baseline.")


if __name__ == "__main__":
    main()