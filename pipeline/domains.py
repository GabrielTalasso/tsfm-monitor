"""The main domains, each with its own page, domains/<id>.html, written whole by prerender.py.

A domain has a page when at least two models were built for it (the "domain" column of
data/features.csv). "domains" are the values of that column that the page covers. The order is
that of the "Main domains" box on the home page. Every statement in "text" comes from the pages
in "sources", which were opened on 2026-12-30: papers of models built for the domain.

"pixels" is the icon, on the same 11 x 11 grid as the icons of the News page (assets/js/news.js):
"#" is a filled pixel, "." is empty.
"""

DOMAIN_PAGES = [
    {
        "id": "finance", "name": "Finance and economics", "domains": ["Finance", "Economics"],
        "short": "Prices, risk and economic indicators.",
        "text": [
            "These models forecast prices, trading volume and how strongly prices move, as well as economic indicators such as inflation. The forecasts support decisions on what to invest in, how much risk to take and when to trade.",
            "Market data are hard to forecast because they are noisy, have sudden jumps and differ from one market to another. Some authors of these models say that general models see few series of this kind in training. Others say that one predicted value is not enough, because risk depends on the whole range of possible outcomes.",
        ],
        "sources": [("KiT", "https://arxiv.org/abs/2609.34507"), ("Kronos", "https://arxiv.org/abs/2508.02739"),
                    ("EXAONE Forecast for Finance", "https://arxiv.org/abs/2609.04239"), ("MacroCast", "https://arxiv.org/abs/2606.28670")],
        # Candlesticks, as in price charts.
        "pixels": [
            ".........#.",
            ".....#...#.",
            ".....#..###",
            "....###.###",
            ".#..#.#.###",
            ".#..#.#.###",
            "###.#.#.###",
            "###.###..#.",
            "###..#...#.",
            "###..#.....",
            ".#.........",
        ],
    },
    {
        "id": "industry", "name": "Industry and physical systems", "domains": ["Industry and physical systems"],
        "short": "Machines, sensors and plants.",
        "text": [
            "These models read sensor signals, such as the vibration of a machine. They help to tell how a machine is working, whether it is moving away from normal operation and whether a failure is coming, so that maintenance can be planned. One of them also simulates what happens in a plant when a setting changes.",
            "Machines follow physical rules, such as inertia and heat, so, some authors say, a model has to capture how the system behaves, not only extend past values. Labeled examples of failures are few, and a model trained on one machine often fails on another. A model trained once on varied data can be reused on new machines.",
        ],
        "sources": [("Saturn", "https://arxiv.org/abs/2612.23735"), ("FreqCondNorm", "https://arxiv.org/abs/2609.20535"),
                    ("PCFM", "https://github.com/software-competence-center-hagenberg/PCFM")],
        # A gear.
        "pixels": [
            "....###....",
            ".##.###.##.",
            ".#########.",
            "..##...##..",
            "###.....###",
            "###.....###",
            "###.....###",
            "..##...##..",
            ".#########.",
            ".##.###.##.",
            "....###....",
        ],
    },
    {
        "id": "health", "name": "Health", "domains": ["Health"],
        "short": "Heart, brain and other body signals.",
        "text": [
            "These models read signals from the body, such as heart (ECG) and brain (EEG) recordings, vital signs and data from wearable devices. Their authors present them for tasks such as predicting organ failure, detecting seizures and filling in missing readings, so that care can start earlier.",
            "Medical data are hard to work with. Measurements come at irregular times and have gaps, few examples are labeled, and privacy rules limit the exchange of data between institutions. A model already trained on large public collections can help where there is little local data.",
        ],
        "sources": [("MIRA", "https://arxiv.org/abs/2506.07584"), ("SOTER", "https://arxiv.org/abs/2609.16804"),
                    ("TSPFN", "https://arxiv.org/abs/2608.31013")],
        # A heart with a cross.
        "pixels": [
            "..##...##..",
            ".####.####.",
            "###########",
            "#####.#####",
            "####...####",
            "#####.#####",
            ".#########.",
            "..#######..",
            "...#####...",
            "....###....",
            ".....#.....",
        ],
    },
    {
        "id": "energy", "name": "Energy", "domains": ["Energy"],
        "short": "Wind power and power outages.",
        "text": [
            "These models forecast how much power wind farms will produce and how power outages will develop over the next days. Wind forecasts help to keep the electric grid stable and to sell the energy. Outage forecasts help to place repair crews before an event.",
            "Wind power changes with the weather, which makes the supply of electricity uncertain. Severe outages are rare in any single region, so there are few local examples to learn from. A model trained on many places can be used at a new wind farm, or in a region with little data of its own.",
        ],
        "sources": [("WindFM", "https://arxiv.org/abs/2509.06311"), ("OutageDiT", "https://arxiv.org/abs/2609.01896")],
        # A lightning bolt.
        "pixels": [
            "......###..",
            ".....###...",
            "....###....",
            "...###.....",
            "..########.",
            "......###..",
            ".....###...",
            "....###....",
            "....##.....",
            "...##......",
            "...#.......",
        ],
    },
    {
        "id": "retail", "name": "Demand and retail", "domains": ["Demand and retail"],
        "short": "Sales, stock and orders.",
        "text": [
            "These models forecast how much of a product or service will be needed. The forecast decides what an organization keeps in stock, how many people it schedules and what it ships. A forecast that is too low leaves customers without the product, and one that is too high wastes resources.",
            "Demand series are often short and zero most of the time, and promotions, holidays or empty shelves change them for reasons that the numbers do not show. The authors of EXAONE Forecast for Demand say that general models see few series like these in training.",
        ],
        "sources": [("EXAONE Forecast for Demand", "https://arxiv.org/abs/2609.30880"),
                    ("IJON-0.0", "https://huggingface.co/forecast-intelligence-labs/IJON-0.0")],
        # A shopping cart.
        "pixels": [
            "##.........",
            ".#.........",
            ".##########",
            ".#.#.#.#.##",
            ".##########",
            "..#.#.#.#.#",
            "..#########",
            "..#........",
            "..########.",
            "...##..##..",
            "...##..##..",
        ],
    },
]
