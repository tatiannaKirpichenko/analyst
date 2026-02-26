import pandas as pd
import numpy as np
import re
from io import StringIO

# Загрузка данных
data = """FIO_owner,Company_name,INN_company,Ownership,Region,Source,Ownership_date
Иванов И.И.,ООО "Ромашка",7701234567,50%,Москва,Kommersant,12.03.2021
Иванов Иван Иванович,ООО Ромашка,7701234567,0.5,Москва,Kommersant,2021-03-12
Сидоров С.С,ООО "Ромашка",7701234567,50 %,Москва,,15/03/2021
Петров Петр Петрович,ООО "Лютик",7801234567,100%,Санкт-Петербург,RBC,01-04-2020
Петров П.П.,ООО "Лютик",7801234567,30%,СПб,Forbes,2022/05/10
Иванов И.И.,ООО "Лютик",7801234567,30 %,Москва,Forbes,10.05.2022
Смирнов А.А.,АО "Вектор",5401234567,25%,Новосибирск,Kommersant,2019-07-01
Смирнов Алексей Алексеевич,АО Вектор,5401234567,0.25,Новосибирск,,01.07.2019
Кузнецова Е.В.,ООО "Альфа",,40%,Москва,RBC,05.06.2020
Орлов Д.Д.,ООО "Альфа",7723456789,70%,Москва,Kommersant,2020-06-05
Орлов Д. Д.,ООО Альфа,7723456789,35%,Москва,Forbes,2021-08-01
Лебедев М.М.,ООО "Гамма",6601234567,,Екатеринбург,Kommersant,12.11.2021
Иванов И.И.,ООО "Гамма",6601234567,60%,Екатеринбург,,2021.11.12"""

df = pd.read_csv(StringIO(data))

# --- ОЧИСТКА И НОРМАЛИЗАЦИЯ ---

# 1. ФИО к формату "Фамилия И.О."
def normalize_fio(name):
    parts = re.sub(r'[^а-яА-ЯёЁ\s.]', '', name).split()
    if len(parts) >= 3:
        return f"{parts[0].capitalize()} {parts[1][0]}.{parts[2][0]}."
    elif len(parts) == 2:
        surname = parts[0].capitalize()
        initials = parts[1].replace('.', '')
        initials = ".".join(list(initials)) + "." if len(initials) > 0 else ""
        return f"{surname} {initials}"
    return name

df['FIO_owner'] = df['FIO_owner'].apply(normalize_fio)

# 2. Названия компаний (без кавычек и лишних пробелов)
df['Company_name'] = df['Company_name'].str.replace('"', '').str.strip().str.replace(r'\s+', ' ', regex=True)

# 3. ИНН к строке и поиск отсутствующих
df['INN_company'] = df['INN_company'].astype(str).str.replace('.0', '', regex=False)
missing_inn = df[df['INN_company'] == 'nan'].copy()
df.loc[df['INN_company'] == 'nan', 'INN_status'] = 'MISSING'

# 4. Ownership к float (0.5 -> 50.0)
def clean_ownership(val):
    if pd.isna(val) or val == '': return np.nan
    val = str(val).replace(' ', '').replace(',', '.')
    if '%' in val:
        return float(val.replace('%', ''))
    try:
        f_val = float(val)
        return f_val * 100 if f_val <= 1.0 else f_val
    except:
        return np.nan

df['Ownership'] = df['Ownership'].apply(clean_ownership)

# 5. Даты к YYYY-MM-DD
df['Ownership_date'] = pd.to_datetime(df['Ownership_date'], dayfirst=False, errors='coerce').dt.strftime('%Y-%m-%d')

# --- АНАЛИЗ ---

# А. Компании с долей > 100% (в один момент времени)
excess_ownership = df.groupby(['Company_name', 'Ownership_date'])['Ownership'].sum()
excess_ownership = excess_ownership[excess_ownership > 100]

# Б. Компании, где доли менялись во времени
ownership_change = df.groupby('Company_name')['Ownership'].nunique()
changed_companies = ownership_change[ownership_change > 1].index.tolist()

# В. Владельцы в нескольких компаниях
multi_owner = df.groupby('FIO_owner')['Company_name'].nunique()
multi_owner = multi_owner[multi_owner > 1]

print("Обработанные данные:")
print(df.head())

