import pandas as pd
import numpy as np

def load_and_clean_data(file_path):
    # 1. load the data
    df = pd.read_csv(file_path)
    
    # 2. convert the data format
    df['Order Date'] = pd.to_datetime(df['Order Date'])
    df['Ship Date'] = pd.to_datetime(df['Ship Date'])
    
    # 3. Feature Engineering: Shipping Lead Time 
    df['Shipping Lead Time'] = (df['Ship Date'] - df['Order Date']).dt.days
    
    # 4. (Negative lead times)
    df = df[df['Shipping Lead Time'] >= 0]
    
    # Missing values handling
    df = df.dropna(subset=['Order Date', 'Ship Date', 'Customer ID', 'State/Province'])
    
    return df

def map_factories(df):
    #  Mappinh dictionary for factory and product
    product_factory_map = {
        "Wonka Bar - Nutty Crunch Surprise": "Lot's O' Nuts",
        "Wonka Bar - Fudge Mallows": "Lot's O' Nuts",
        "Wonka Bar -Scrumdiddlyumptious": "Lot's O' Nuts",
        "Wonka Bar - Milk Chocolate": "Wicked Choccy's",
        "Wonka Bar - Triple Dazzle Caramel": "Wicked Choccy's",
        "Laffy Taffy": "Sugar Shack",
        "SweeTARTS": "Sugar Shack",
        "Nerds": "Sugar Shack",
        "Fun Dip": "Sugar Shack",
        "Fizzy Lifting Drinks": "Sugar Shack",
        "Everlasting Gobstopper": "Secret Factory",
        "Hair Toffee": "The Other Factory",
        "Lickable Wallpaper": "Secret Factory",
        "Wonka Gum": "Secret Factory",
        "Kazookles": "The Other Factory"
    }
    
    #  (Coordinates)
    factory_coords = {
        "Lot's O' Nuts": {"Factory_Lat": 32.881893, "Factory_Lon": -111.768036},
        "Wicked Choccy's": {"Factory_Lat": 32.076176, "Factory_Lon": -81.088371},
        "Sugar Shack": {"Factory_Lat": 48.119140, "Factory_Lon": -96.181150},
        "Secret Factory": {"Factory_Lat": 41.446333, "Factory_Lon": -90.565487},
        "The Other Factory": {"Factory_Lat": 35.117500, "Factory_Lon": -89.971107}
    }
    
    #  map the name of factory
    df['Factory'] = df['Product Name'].map(product_factory_map)
    
    #  joint factory coordination
    df['Factory_Lat'] = df['Factory'].apply(lambda x: factory_coords[x]['Factory_Lat'] if pd.notnull(x) else np.nan)
    df['Factory_Lon'] = df['Factory'].apply(lambda x: factory_coords[x]['Factory_Lon'] if pd.notnull(x) else np.nan)
    
    # Route language(Factory to Customer State)
    df['Route'] = df['Factory'] + " → " + df['State/Province']
    
    return df

def calculate_route_kpis(df, delay_threshold=5):
    # Route gruping and igrigation
    route_summary = df.groupby('Route').agg(
        Total_Shipments=('Row ID', 'count'),
        Avg_Lead_Time=('Shipping Lead Time', 'mean'),
        Std_Lead_Time=('Shipping Lead Time', 'std'),
        Total_Sales=('Sales', 'sum')
    ).reset_index()
    
    # Delay Frequency  (% of shipments > threshold)
    df['Is_Delayed'] = df['Shipping Lead Time'] > delay_threshold
    delay_counts = df.groupby('Route')['Is_Delayed'].mean().reset_index()
    delay_counts.columns = ['Route', 'Delay_Frequency']
    delay_counts['Delay_Frequency'] = delay_counts['Delay_Frequency'] * 100
    
    #  merge the both data formats
    route_metrics = pd.merge(route_summary, delay_counts, on='Route')
    
    # Efficiency Score 
    # score bet 0-100
    route_metrics['Efficiency_Score'] = 100 - (
        (route_metrics['Avg_Lead_Time'] / route_metrics['Avg_Lead_Time'].max() * 50) + 
        (route_metrics['Delay_Frequency'] / 100 * 50)
    )
    
    return route_metrics

# 
if __name__ == "__main__":
    # sample_data.csv update
    try:
        data = load_and_clean_data('sample_data.csv')
        data = map_factories(data)
        metrics = calculate_route_kpis(data)
        print("Top 5 Efficient Routes:")
        print(metrics.sort_values(by='Efficiency_Score', ascending=False).head())
    except FileNotFoundError:
        print('sample_data.csv')
