import os
import pandas as pd

def load_sample_dataset():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_path = os.path.join(base_dir, 'data', 'random_building_health_dataset.xlsx')
    return pd.read_excel(data_path, engine='openpyxl')

def combine_data():
    df = load_sample_dataset()
    return df


