

# swemaps

Maps of Sweden in
[GeoParquet](https://github.com/opengeospatial/geoparquet).

The parquets have been created from files published by:

- [Statistics
  Sweden](https://www.scb.se/hitta-statistik/regional-statistik-och-kartor/regionala-indelningar/)

- [The Swedish Agency for Economic and Regional
  Growth](https://tillvaxtverket.se/tillvaxtverket/statistikochanalys/statistikomregionalutveckling/regionalaindelningar/faregioner.1799.html)

- [Swedish Election
  Authority](https://www.val.se/valresultat-och-statistik/statistik-och-data)

The map data includes counties, municipalities, electoral districts and
FA regions. The original geometries have been transformed from SWEREF 99
TM (EPSG:3006) to WGS 84 longitude/latitude (OGC:CRS84) for better
out-of-the-box compatibility with interactive and web-based toolkits
such as Folium and Plotly. The column names have also been somewhat
sanitized (e.g. `KnKod` -\> `kommun_kod`).

The package gets you the file path so that you can load it with your
prefered tool, for example PyArrow or GeoPandas. An extra convenience
function is included to quickly convert a PyArrow Table object to
GeoJSON.

Made for Python with inspiration from
[swemaps2](https://github.com/filipwastberg/swemaps2).

## PyArrow example with Plotly

Load the map for the specified type.

``` python
import plotly.express as px
import pyarrow.parquet as pq
import swemaps

kommuner = pq.read_table(swemaps.get_path("kommun"))

# Use the convenience function to turn the Table object into GeoJSON
geojson = swemaps.table_to_geojson(kommuner)
```

Here’s a dataframe with municipalities and some random values that we
can plot.

    shape: (290, 2)
    ┌────────────────┬────────────┐
    │ kommun         ┆ some_value │
    │ ---            ┆ ---        │
    │ str            ┆ i64        │
    ╞════════════════╪════════════╡
    │ Upplands Väsby ┆ 495        │
    │ Vallentuna     ┆ 541        │
    │ Österåker      ┆ 577        │
    │ Värmdö         ┆ 938        │
    │ Järfälla       ┆ 817        │
    │ …              ┆ …          │
    │ Luleå          ┆ 759        │
    │ Piteå          ┆ 113        │
    │ Boden          ┆ 753        │
    │ Haparanda      ┆ 129        │
    │ Kiruna         ┆ 434        │
    └────────────────┴────────────┘

Use Plotly to create a choropleth using the dataframe and GeoJSON

``` python
fig = px.choropleth(
    df,
    geojson=geojson,
    color="some_value",
    locations="kommun",
    featureidkey="properties.kommun",
    projection="mercator",
    color_continuous_scale="Viridis",
    fitbounds="locations",
    basemap_visible=False,
)

# Make the color bar a little nicer and smaller
fig.update_layout(
    coloraxis_colorbar=dict(x=0.75, xanchor="left", len=0.3, thickness=15)
)

fig.show()
```

<img
src="README_files/figure-commonmark/plot-municipalities-output-1.png"
id="plot-municipalities" />

You might want to subset the map of municipalities for a specific county
or a group of counties. Since the geometry is loaded as a PyArrow table
the filter operation is straightforward.

``` python
import pyarrow.compute as pc

print(kommuner.schema)
```

    kommun_kod: string
    kommun: string
    geometry: binary
      -- field metadata --
      ARROW:extension:metadata: '{}'
      ARROW:extension:name: 'geoarrow.wkb'
    -- schema metadata --
    geo: '{"version":"2.0.0","primary_column":"geometry","columns":{"geometry' + 118
    description: 'Simple municipality boundaries of Sweden, suitable for them' + 10

From checking out the schema we can use the `kommun_kod` to filter.

``` python
# County code for Skåne is 12
kommuner_skane = kommuner.filter(pc.starts_with(pc.field("kommun_kod"), "12"))


geojson_skane = swemaps.table_to_geojson(kommuner_skane)
```

You could also use list comprehension on the GeoJSON to filter it.

``` python
geojson["features"] = [
    feature
    for feature in geojson["features"]
    if feature["properties"]["kommun_kod"].startswith("12")
]
```

Anyway, now we can plot Skåne.

``` python
skane = px.choropleth(
    df,
    geojson=geojson_skane,
    color="some_value",
    locations="kommun",
    featureidkey="properties.kommun",
    projection="mercator",
    color_continuous_scale="Thermal",
    fitbounds="locations",
    basemap_visible=False,
    title="Skåne municipalities",
)

skane.update_layout(
    coloraxis_colorbar=dict(len=0.3, thickness=15), margin=dict(l=20, r=20, t=40, b=20)
)

skane.show()
```

<img src="README_files/figure-commonmark/plot-skane-output-1.png"
id="plot-skane" />

## GeoPandas and plotnine

Another possibility is to load the GeoParquet into a GeoDataFrame.

``` python
import geopandas as gpd

gdf = gpd.read_parquet(swemaps.get_path("lan"))

print(gdf.head())
```

      lan_kod                lan  \
    0      01     Stockholms län   
    1      03        Uppsala län   
    2      04  Södermanlands län   
    3      05  Östergötlands län   
    4      06     Jönköpings län   

                                                geometry  
    0  MULTIPOLYGON (((17.24034 59.24219, 17.28475 59...  
    1  POLYGON ((17.36606 59.61224, 17.35475 59.60292...  
    2  POLYGON ((15.95815 58.96497, 15.8613 58.99856,...  
    3  POLYGON ((14.93369 58.13112, 14.89472 58.08986...  
    4  POLYGON ((14.98311 57.9345, 15.00458 57.89598,...  

And we can also have a quick look.

``` python
gdf.plot()
```

<img src="README_files/figure-commonmark/gdf-plot-output-1.png"
id="gdf-plot" />

For best results with `plotnine` you can either reproject to SWEREF 99
TM or set the aspect ratio in `coord_fixed()`. A ratio of around 1.96 to
1.98 should be near optimal.

``` python
from plotnine import (
    ggplot,
    aes,
    geom_map,
    coord_fixed,
    scale_fill_cmap,
    theme,
    element_blank,
    element_rect,
)

# Insert some random values
gdf["some_value"] = np.random.randint(1, 600, size=len(gdf["lan"]))

# Reproject back to SWEREF 99 TM
gdf = gdf.to_crs("EPSG:3006")

plot = (
    ggplot(gdf, aes(fill="some_value"))
    + geom_map(show_legend=False)
    + coord_fixed()  # Or skip the reprojection above and set ratio manually here
    + scale_fill_cmap("YlGnBu")
    + theme(
        axis_ticks=element_blank(),
        panel_background=element_rect(fill="white"),
        axis_text_x=element_blank(),
        axis_text_y=element_blank(),
    )
)
```

| SWEREF 99 TM                 | OGC:CRS84                   |
|------------------------------|-----------------------------|
| ![](README_files/sweref.png) | ![](README_files/crs84.png) |

## Additional map data

Larger datasets including geometries for electoral districts, RegSO, and
DeSO can be manually fetched. Once downloaded the files are cached for
efficient reuse.

``` python
districts = swemaps.fetch_map("valdistrikt_2026")
districts
```

    PosixPath('/home/stefur/.cache/swemaps-data/main/valdistrikt_2026.parquet')

``` python
print(gpd.read_parquet(districts).head())
```

      valdistrikt_kod   valdistrikt lan_kod       lan riksdagsvalkrets_kod  \
    0        10820101       Högadal      10  Blekinge                   10   
    1        10820102  Prästslätten      10  Blekinge                   10   
    2        10820103   Stadsporten      10  Blekinge                   10   
    3        10820104        Torget      10  Blekinge                   10   
    4        10820105    Österslätt      10  Blekinge                   10   

      riksdagsvalkrets kommun_kod     kommun kommunvalkrets_kod kommunvalkrets  \
    0     Blekinge län       1082  Karlshamn             108200      Karlshamn   
    1     Blekinge län       1082  Karlshamn             108200      Karlshamn   
    2     Blekinge län       1082  Karlshamn             108200      Karlshamn   
    3     Blekinge län       1082  Karlshamn             108200      Karlshamn   
    4     Blekinge län       1082  Karlshamn             108200      Karlshamn   

      region_kod           region regionvalkrets_kod     regionvalkrets  \
    0         10  Region Blekinge               1003  Karlshamnskretsen   
    1         10  Region Blekinge               1003  Karlshamnskretsen   
    2         10  Region Blekinge               1003  Karlshamnskretsen   
    3         10  Region Blekinge               1003  Karlshamnskretsen   
    4         10  Region Blekinge               1003  Karlshamnskretsen   

                                                geometry  
    0  MULTIPOLYGON (((14.85141 56.18981, 14.85116 56...  
    1  MULTIPOLYGON (((14.86956 56.19034, 14.86934 56...  
    2  MULTIPOLYGON (((14.85567 56.17799, 14.85531 56...  
    3  MULTIPOLYGON (((14.86623 56.17362, 14.86579 56...  
    4  MULTIPOLYGON (((14.86929 56.16987, 14.86901 56...  
