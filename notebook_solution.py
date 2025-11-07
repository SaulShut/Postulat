# ===================================================
# SOLUCIÓN 1: Agregar path e importar
# ===================================================
import sys
from pathlib import Path

# Agregar el directorio al path de Python
notebook_dir = Path.cwd()
if str(notebook_dir) not in sys.path:
    sys.path.insert(0, str(notebook_dir))

# Ahora sí importar
from improved_visualization import ProtectedAreasVisualizer

visualizer = ProtectedAreasVisualizer(resultados, PAIS_ISO3, OUTPUT_DIRS)
visualizer.mostrar()


# ===================================================
# SOLUCIÓN 2: Código inline (copiar y pegar en notebook)
# ===================================================
"""
Si prefieres tener todo el código en el notebook sin importar,
copia el siguiente bloque completo en una celda:
"""

# INICIO DEL CÓDIGO - Copiar desde aquí
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import gc

import ipywidgets as widgets
from IPython.display import display
import leafmap
import geopandas as gpd


# Constantes de configuración
MAP_CONFIG = {
    'height': '700px',
    'width': '100%',
    'style': {
        'color': '#2E7D32',
        'fillColor': '#4CAF50',
        'fillOpacity': 0.6,
        'weight': 2
    }
}

WIDGET_CONFIG = {
    'slider_width': '500px',
    'description_width': '50px'
}

CRS_TARGET = 'EPSG:4326'


class ProtectedAreasVisualizer:
    """Visualizador interactivo de áreas protegidas por año."""

    def __init__(self, resultados: List[Dict], pais_iso3: str, output_dirs: Dict):
        self.resultados = resultados
        self.pais_iso3 = pais_iso3
        self.output_dirs = output_dirs
        self.años_disponibles = self._obtener_años_disponibles()

    def _obtener_años_disponibles(self) -> List[int]:
        """Obtiene lista de años con GeoPackages disponibles."""
        años_con_gpkg = []
        años_unicos = sorted(set(r['YEAR'] for r in self.resultados))

        for año in años_unicos:
            gpkg_path = self._construir_ruta_gpkg(año)
            if gpkg_path.exists():
                años_con_gpkg.append(año)

        return años_con_gpkg

    def _construir_ruta_gpkg(self, año: int) -> Path:
        """Construye la ruta al archivo GeoPackage para un año dado."""
        gpkg_dir = self.output_dirs['gpkg']
        filename = f"{self.pais_iso3}_protected_areas_{año}.gpkg"
        return Path(gpkg_dir) / filename

    def _encontrar_año_mas_cercano(self, año_objetivo: int) -> int:
        """Encuentra el año disponible más cercano al objetivo."""
        if año_objetivo in self.años_disponibles:
            return año_objetivo

        años_anteriores = [a for a in self.años_disponibles if a <= año_objetivo]
        return max(años_anteriores) if años_anteriores else self.años_disponibles[0]

    def _obtener_datos_año(self, año: int) -> Optional[Dict]:
        """Obtiene los datos estadísticos de un año específico."""
        return next((r for r in self.resultados if r['YEAR'] == año), None)

    def _mostrar_informacion(self, año_seleccionado: int, año_cargado: int,
                            info_output: widgets.Output) -> None:
        """Muestra información estadística del año seleccionado."""
        info_output.clear_output()

        with info_output:
            datos = self._obtener_datos_año(año_seleccionado)
            if not datos:
                print(f"⚠️  No hay datos disponibles para {año_seleccionado}")
                return

            separador = '=' * 70
            print(f"\n{separador}")
            print(f"📅 Año: {año_seleccionado}")
            print(f"📊 Áreas protegidas: {datos['NUM_AREAS']:,}")
            print(f"📏 Área efectiva: {datos['AREA_EFECTIVA_KM2']:,.2f} km²")

            if año_cargado != año_seleccionado:
                print(f"🗺️  Visualizando año {año_cargado} (más cercano disponible)")

            print(f"{separador}\n")

    def _cargar_geodataframe(self, año: int) -> Optional[gpd.GeoDataFrame]:
        """Carga el GeoDataFrame desde el archivo GeoPackage."""
        try:
            gpkg_path = self._construir_ruta_gpkg(año)
            gdf = gpd.read_file(gpkg_path)

            if gdf.crs != CRS_TARGET:
                gdf = gdf.to_crs(CRS_TARGET)

            return gdf

        except Exception as e:
            print(f"❌ Error al cargar {gpkg_path.name}: {e}")
            return None

    def _crear_mapa(self, gdf: gpd.GeoDataFrame, año: int) -> leafmap.Map:
        """Crea un mapa de Leaflet con las áreas protegidas."""
        m = leafmap.Map(
            height=MAP_CONFIG['height'],
            width=MAP_CONFIG['width']
        )

        m.add_gdf(
            gdf,
            layer_name=f"{self.pais_iso3} - {año}",
            style=MAP_CONFIG['style'],
            info_mode='on_click'
        )

        m.zoom_to_gdf(gdf)
        return m

    def _actualizar_mapa(self, año_slider: widgets.IntSlider,
                        info_output: widgets.Output,
                        map_output: widgets.Output,
                        change=None) -> None:
        """Actualiza el mapa cuando cambia el slider."""
        año_seleccionado = año_slider.value
        año_cargado = self._encontrar_año_mas_cercano(año_seleccionado)

        map_output.clear_output()
        self._mostrar_informacion(año_seleccionado, año_cargado, info_output)

        with map_output:
            gdf = self._cargar_geodataframe(año_cargado)
            if gdf is None:
                return

            try:
                mapa = self._crear_mapa(gdf, año_cargado)
                display(mapa)
                print(f"✅ Mapa cargado: {self._construir_ruta_gpkg(año_cargado).name}")

            except Exception as e:
                print(f"❌ Error al crear mapa: {e}")

            finally:
                del gdf
                gc.collect()

    def _crear_controles(self) -> Tuple[widgets.IntSlider, widgets.Output, widgets.Output]:
        """Crea los widgets de control de la interfaz."""
        año_slider = widgets.IntSlider(
            value=self.años_disponibles[-1],
            min=self.años_disponibles[0],
            max=self.años_disponibles[-1],
            step=1,
            description='Año:',
            continuous_update=False,
            style={'description_width': WIDGET_CONFIG['description_width']},
            layout=widgets.Layout(width=WIDGET_CONFIG['slider_width'])
        )

        info_output = widgets.Output()
        map_output = widgets.Output()

        return año_slider, info_output, map_output

    def mostrar(self) -> None:
        """Muestra la interfaz interactiva completa."""
        if not self.años_disponibles:
            print("⚠️  No hay GeoPackages disponibles para visualizar")
            print("   Ejecuta primero la sección de procesamiento")
            return

        print(f"\n🗺️  Preparando visualización de {self.pais_iso3}...\n")
        print(f"📊 Años disponibles: {len(self.años_disponibles)} "
              f"({self.años_disponibles[0]}-{self.años_disponibles[-1]})")

        año_slider, info_output, map_output = self._crear_controles()

        año_slider.observe(
            lambda change: self._actualizar_mapa(año_slider, info_output, map_output, change),
            names='value'
        )

        separador = '=' * 70
        print(f"\n{separador}")
        print(f"🎮 MAPA INTERACTIVO - {self.pais_iso3}")
        print(f"{separador}\n")

        interface = widgets.VBox([año_slider, info_output, map_output])
        display(interface)

        self._actualizar_mapa(año_slider, info_output, map_output)


# USO: Ejecutar esto después de definir la clase
if len(resultados) > 0:
    try:
        visualizer = ProtectedAreasVisualizer(resultados, PAIS_ISO3, OUTPUT_DIRS)
        visualizer.mostrar()
    except ImportError as ie:
        print(f"⚠️  Falta librería: {ie}")
        print("📦 pip install leafmap ipywidgets geopandas")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
else:
    print("\n⚠️  No hay datos para visualizar")

# FIN DEL CÓDIGO - Copiar hasta aquí
