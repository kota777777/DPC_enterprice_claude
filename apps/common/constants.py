YEAR_DIR_MAP = {
    2019: '1_令和元年度',
    2020: '2_令和2年度',
    2021: '3_令和3年度',
    2022: '4_令和4年度',
    2023: '5_令和5年度',
}

# Files that only exist from R4 (2022) onwards
R4_ONLY_FILES = [
    '重症度等の入力状況.xlsx',
    'SOFAスコアの入力状況.xlsx',
    'pSOFAスコアの入力状況.xlsx',
]

# Year label mapping
YEAR_LABEL_MAP = {
    2019: '令和元年度',
    2020: '令和2年度',
    2021: '令和3年度',
    2022: '令和4年度',
    2023: '令和5年度',
}

# Column offsets in multi-year files (0-based)
# Each year block has 8 columns: count, mean, cv, min, p25, p50, p75, max
LOS_YEAR_OFFSETS = {
    2019: 3,
    2020: 11,
    2021: 19,
    2022: 27,
    2023: 35,
}
