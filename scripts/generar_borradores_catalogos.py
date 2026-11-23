"""Genera `catalogos/parametros.csv` y `catalogos/estaciones.csv` desde el CSV original.

Es la fuente reproducible de la curación: primero aplica reglas sobre el nombre
(borrador) y luego las correcciones manuales (diccionarios MANUAL_* y
PARAMETROS_*) hechas revisando los datos reales. `laboratorios.csv` se escribe a
mano y no lo toca este script.

    uv run python scripts/generar_borradores_catalogos.py

Formato de `id_sitio`: `<cuerpo_agua_slug>__<nombre_slug>` del representante
(orden alfabético) del grupo de estaciones que comparten (cuerpo_agua, nombre)
o coordenadas. Una misma ubicación física muestreada como agua (A), sedimento (S)
y biota (B) comparte `id_sitio`.
"""
import re
import unicodedata

import pandas as pd

from poal.lectura import leer_original
from poal.rutas import CATALOGOS, CRUDO

# ---------------------------------------------------------------- parámetros
# parametro -> (variable, analito, fraccion, expresado_como, unidad, factor, min, max, nota)
# Las columnas `familia` y `aplicar_regla_escala` se derivan de `indicador`.
_METALES = {  # nombre base -> analito
    "Aluminio": "aluminio", "Arsénico": "arsenico", "Cadmio": "cadmio", "Cobre": "cobre",
    "Cromo": "cromo", "Hierro": "hierro", "Mercurio": "mercurio", "Plomo": "plomo",
    "Zinc": "zinc",
}
_HAPS = {  # parametro -> variable (HAP individual, µg/L en agua, mg/kg en sedimento)
    "Acenafteno": "acenafteno", "Acenaftileno": "acenaftileno", "Antraceno": "antraceno",
    "Benzo(a)antraceno": "benzo_a_antraceno", "Benzo(a)pireno": "benzo_a_pireno",
    "Benzo(b)fluoranteno": "benzo_b_fluoranteno", "Benzo(ghi)perileno": "benzo_ghi_perileno",
    "Benzo(k)fluoranteno": "benzo_k_fluoranteno", "Criseno": "criseno",
    "Díbenzo(a,h)antraceno": "dibenzo_ah_antraceno", "Fenantreno": "fenantreno",
    "Fluoranteno": "fluoranteno", "Fluoreno": "fluoreno",
    "Indeno(1 2 3-cd)pireno": "indeno_123cd_pireno", "Naftaleno": "naftaleno", "Pireno": "pireno",
}
_NOTA_SED = "sedimento/biota en mg/kg (se resuelve por matriz en E3)"
_NOTA_HAP = "agua en ug/L; sedimento en mg/kg (se resuelve por matriz en E3)"

# (variable, analito, fraccion, expresado_como, unidad, factor, min, max, nota)
PARAMETROS_MANUAL = {
    "Aluminio": ("aluminio_total", "aluminio", "total", "", "ug/L", 1.0, 0, None,
                 "sin fraccion en origen; se asume total"),
    "Aceites y Grasas": ("aceites_grasas", "aceites_grasas", "", "", "mg/L", 1.0, 0, None, ""),
    "Amonio": ("n_amonio", "amonio", "", "NH4", "mg/L", 0.7765, 0, None,
               "NH4 -> N: x 0,7765"),
    "Nitrógeno Amonio": ("n_amonio", "amonio", "", "N", "mg/L", 1.0, 0, None, "ya expresado como N"),
    "Nitrato": ("n_nitrato", "nitrato", "", "NO3", "mg/L", 0.2259, 0, None,
                "NO3 -> N: x 0,2259 (= 1/4,427)"),
    "Nitrógeno Nitrato": ("n_nitrato", "nitrato", "", "N", "mg/L", 1.0, 0, None,
                          "ya expresado como N"),
    "Nitrito": ("nitrito", "nitrito", "", "", "mg/L", 1.0, 0, None,
                "forma de expresion (NO2 o N) no confirmada; factor 1 por defecto, revisar"),
    "Nitrito más Nitrato en lagos": ("nitrito_nitrato_lagos", "nitrito_nitrato", "", "", "mg/L", 1.0, 0, None,
                                     "forma de expresion no confirmada; factor 1, revisar"),
    "Nitrógeno Total": ("nitrogeno_total", "nitrogeno", "total", "N", "mg/L", 1.0, 0, None, _NOTA_SED),
    "Nitrógeno Total Kjeldahl": ("nitrogeno_kjeldahl", "nitrogeno_kjeldahl", "total", "N", "mg/L", 1.0, 0, None,
                                 _NOTA_SED),
    "Fosfato": ("fosfato_p", "fosfato", "", "P", "mg/L", 1.0, 0, None,
                "supuesto: expresado como P (Fosfato = Fosforo Total, ratio 1,00 en 1.289 muestras)"),
    "P - Fosfato": ("fosfato_p", "fosfato", "", "P", "mg/L", 1.0, 0, None, "expresado como P"),
    "Fósforo Total": ("fosforo_total", "fosforo", "total", "P", "mg/L", 1.0, 0, None, _NOTA_SED),
    "Carbono Orgánico Total": ("carbono_organico_total", "carbono_organico", "total", "C", "mg/L", 1.0, 0, None,
                               "agua en mg/L; sedimento en % (se resuelve por matriz en E3)"),
    "Materia Orgánica": ("materia_organica", "materia_organica", "", "", "%", 1.0, 0, 100, ""),
    "Clorofila a": ("clorofila_a", "clorofila_a", "", "", "ug/L", 1.0, 0, None,
                    "origen mezcla mg/L y ug/L; revisar unidad por grupo en E3"),
    "Coliformes Fecales": ("coliformes_fecales", "coliformes_fecales", "", "", "NMP/100 ml", 1.0, 0, None,
                           "biota en NMP/100 g; sin regla de escala"),
    "Coliformes Totales": ("coliformes_totales", "coliformes_totales", "", "", "NMP/100 ml", 1.0, 0, None,
                           "sin regla de escala"),
    "Cromo Hexavalente": ("cromo_hexavalente", "cromo", "hexavalente", "", "ug/L", 1.0, 0, None, ""),
    "Demanda Biológica de Oxigeno (DBO5 20C)": ("dbo5", "dbo5", "", "", "mg/L", 1.0, 0, None, ""),
    "Demanda Química de Oxígeno (DQO)": ("dqo", "dqo", "", "", "mg/L", 1.0, 0, None, ""),
    "Oxigeno Disuelto": ("oxigeno_disuelto", "oxigeno", "disuelto", "", "mg/L", 1.0, 0, 20,
                         "limite fisico 20 mg/L"),
    "Solidos Disueltos": ("solidos_disueltos", "solidos", "disuelto", "", "mg/L", 1.0, 0, 45000,
                          "limite fisico 45.000 mg/L (mar)"),
    "Solidos Suspendidos": ("solidos_suspendidos", "solidos", "suspendido", "", "mg/L", 1.0, 0, None, ""),
    "Humedad 105C": ("humedad_105c", "humedad", "105c", "", "%", 1.0, 0, 100, "solo sedimento"),
    "Humedad 35C": ("humedad_35c", "humedad", "35c", "", "%", 1.0, 0, 100, "solo sedimento"),
    "Diclorodifeniltricloroetano (DDT)": ("ddt", "ddt", "", "", "mg/L", 1.0, 0, None,
                                          "unidad origen mg/L; canonica por confirmar (ug/L?)"),
    "Pesticidas Organoclorados": ("pesticidas_organoclorados", "pesticidas_organoclorados", "", "", "mg/L",
                                  1.0, 0, None, "unidad origen mg/L; canonica por confirmar (ug/L?)"),
    "Policlorobifenilos (PCBs)": ("pcbs", "pcbs", "", "", "ug/L", 1.0, 0, None,
                                  "agua en ppb = ug/L; sedimento en ug/kg"),
    "Hidrocarburo aromático policíclico (HAPs)": ("haps_total", "haps", "total", "", "ug/L", 1.0, 0, None,
                                                  _NOTA_HAP),
    "Hidrocarburos Totales": ("hidrocarburos_totales", "hidrocarburos", "total", "", "mg/L", 1.0, 0, None,
                              "sedimento en mg/kg"),
    "Hidrocarburos fijos": ("hidrocarburos_fijos", "hidrocarburos", "fijos", "", "mg/L", 1.0, 0, None, ""),
    "Hidrocarburos volatiles": ("hidrocarburos_volatiles", "hidrocarburos", "volatiles", "", "mg/L", 1.0, 0,
                                None, ""),
    "Hidrocarburos Fijos (HF C34C50)": ("hidrocarburos_fijos_c34c50", "hidrocarburos", "fijos_c34c50", "",
                                        "mg/kg", 1.0, 0, None, "solo sedimento"),
    "Hidrocarburos volatiles (HV C5C10)": ("hidrocarburos_volatiles_c5c10", "hidrocarburos",
                                           "volatiles_c5c10", "", "mg/kg", 1.0, 0, None, "solo sedimento"),
    "Pentaclorofenol": ("pentaclorofenol", "pentaclorofenol", "", "", "mg/kg", 1.0, 0, None, "solo sedimento"),
    "Xileno": ("xileno", "xileno", "", "", "mg/kg", 1.0, 0, None, "solo sedimento"),
    "Fango": ("fango", "fango", "", "", "%", 1.0, 0, 100, ""),
}
_GRANULO = {
    "Arena Fina 0.125mm": "arena_fina", "Arena Gruesa 0.5mm": "arena_gruesa",
    "Arena Media 0.25mm": "arena_media", "Arena Muy Fina 0.063mm": "arena_muy_fina",
    "Arena Muy Gruesa 10mm": "arena_muy_gruesa", "Grava Muy Fina 20mm": "grava_muy_fina",
}
for _n, _v in _GRANULO.items():
    PARAMETROS_MANUAL[_n] = (_v, _v, "", "", "%", 1.0, 0, 100, "")
for _n, _v in _HAPS.items():
    PARAMETROS_MANUAL[_n] = (_v, _v, "", "", "ug/L", 1.0, 0, None, _NOTA_HAP)

_FAMILIA = {
    "Metales y metaloides": "metales", "Compuestos inorgánicos": "nutrientes",
    "Compuestos orgánicos": "organicos", "Indicadores biológicos": "biologica",
    "Indicadores físico-químicos": "fisicoquimica", "Granulometría": "granulometria",
}


def proponer_parametro(nombre: str, indicador: str) -> dict:
    """Regla sobre el nombre (sufijo Total/Disuelto): metales; el resto va por PARAMETROS_MANUAL."""
    familia = _FAMILIA[indicador]
    if nombre in PARAMETROS_MANUAL:
        var, ana, fra, exp, uni, fac, mn, mx, nota = PARAMETROS_MANUAL[nombre]
    else:
        m = re.fullmatch(r"(\w+) (Total|Disuelto)", nombre)
        assert m and m.group(1) in _METALES, f"parametro sin regla: {nombre}"
        ana = _METALES[m.group(1)]
        fra = m.group(2).lower()
        var, exp, uni, fac, mn, mx = f"{ana}_{fra}", "", "ug/L", 1.0, 0, None
        nota = _NOTA_SED if fra == "total" else ""
    if familia == "granulometria":
        assert (mn, mx, uni) == (0, 100, "%")
    return {
        "parametro": nombre, "variable": var, "analito": ana, "fraccion": fra,
        "expresado_como": exp, "familia": "microbiologica" if nombre.startswith("Coliformes") else familia,
        "unidad_canonica": uni, "factor_forma": fac,
        "aplicar_regla_escala": not nombre.startswith("Coliformes"),
        "min_fisico": mn, "max_fisico": mx, "nota": nota,
    }


# ----------------------------------------------------------------- estaciones
MACROZONA = {
    "Arica y Parinacota": "norte", "Tarapacá": "norte", "Antofagasta": "norte",
    "Atacama": "norte_chico", "Coquimbo": "norte_chico",
    "Valparaíso": "centro", "Libertador General Bernardo O'Higgins": "centro",
    "Ñuble": "centro_sur", "Biobío": "centro_sur", "La Araucanía": "centro_sur",
    "Los Ríos": "sur", "Los Lagos": "sur",
    "Aysén del General Carlos Ibáñez del Campo": "austral",
    "Magallanes y de la Antártica Chilena": "austral",
}
UNIFICAR = {"010-A-La": "010-A-Lo", "A10-A-Lo": "010-A-Lo", "020-A-La": "020-A-Lo", "020-S- Cd": "020-S-Cd"}
COORD_DUDOSA = {"060-A-Me", "080-A-Me", "020-A-Lpg", "030-A-Lpg"}
ZONAS_SACRIFICIO = {"Tocopilla", "Mejillones", "Huasco", "Quintero", "Puchuncaví", "Coronel"}
NORM_CUERPO = {"CHANARAL": "CHAÑARAL", "SENO RELONCAVI": "SENO DE RELONCAVI"}

# Palabras clave, en orden de prioridad (la primera que calza gana).
REGLAS_SITIO = [
    ("emisario", r"emisario|descarga"),
    ("control", r"control"),
    ("desembocadura", r"desembocadura|\bri[oó]\b|estero"),
    ("industrial", r"pesquer|codelco|\benap\b|termo|fundici|planta|golden|huachipato|celulosa|desalador"),
    ("portuario", r"muelle|poza|terminal|sitio|\bmolo\b"),
    ("playa_caleta", r"playa|caleta"),
    ("abierto", r"\bcentro\b|mar afuera|pelagial"),
]
# Curación manual por nombre de estación (falsos positivos y sitios sin palabra clave).
MANUAL_SITIO = {
    # falsos positivos de palabra clave
    "Puerto Río Tranquilo": "abierto",              # pueblo del lago, no río
    "Escuela Industrial": "abierto",                # nombre de colegio, no industria
    "Emisario Puerto Varas": "emisario",
    "Cerca boya descarga terminal petrolero": "portuario",
    "Cuadra terminal pesquero ruso": "portuario",
    "Muelle Soquimich": "industrial",               # muelle de empresa química
    "Sector Escuadrón frente a Oxiquim": "industrial",
    "Superboya (RPC)": "industrial",                # boya petrolera de Quintero
    "ESSBIO Tomé": "emisario",                      # sanitaria; supuesto, revisar
    # puertos reconocibles sin palabra clave
    "Puerto Lirquén": "portuario", "Puerto Penco": "portuario", "Puerto San Vicente": "portuario",
    "Sector Puerto Coquimbo": "portuario", "Antepuerto": "portuario", "Weste Rompeolas": "portuario",
    "Punta espigon": "portuario", "Frente Puerto Antiguo de Antofagasta": "portuario",
    "Zona Espera Práctico": "portuario", "Sector Emporchi": "portuario",
    "Lado Norte Brazo Mecánico": "portuario", "Norte Muelle Guacolda II": "portuario",
    "Muelle Guacolda 2": "portuario", "Balneario Municipal": "playa_caleta",
    # nombres de pueblos/localidades (no son puerto): abierto confirmado
    "Puerto Ibáñez": "abierto", "Puerto Octay": "abierto", "Puerto Cristal": "abierto",
    "Puerto Fonck": "abierto", "Puerto Varas": "abierto", "Frente Puerto Klocker": "abierto",
    "Puerto Guadal": "abierto", "Puerto Las Vertientes": "abierto", "Frente Puerto Navarino": "abierto",
    "Frente Pto. Toro (cerca de Faro)": "abierto", "Frente Pto. Laforest": "abierto",
    "Aeropuerto Diego Aracena": "abierto", "Sector Estación Trenes": "abierto",
    "Frente Estacion Trenes": "abierto",
}


def tipo_sitio(nombre: str) -> tuple[str, str]:
    if nombre in MANUAL_SITIO:
        return MANUAL_SITIO[nombre], "manual"
    for tipo, patron in REGLAS_SITIO:
        if re.search(patron, nombre.lower()):
            return tipo, "palabra_clave"
    return "abierto", "por_defecto"


def tipo_cuerpo(cuerpo: str) -> str:
    if cuerpo.startswith("LAGO"):
        return "lago"
    if cuerpo.startswith("RIO") or cuerpo == "TUBUL RAQUI":
        return "rio"
    if cuerpo.startswith("CANAL"):
        return "canal"
    if cuerpo.startswith("SENO"):
        return "seno"
    if cuerpo == "ISLA DE PASCUA":
        return "isla"
    return "puerto_bahia"


def _slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def _decimales(v: str) -> int:
    return len(v.split(".")[1]) if "." in v else 0


def construir_estaciones(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("cod_estacion").agg(
        region=("region", "first"), comuna=("comuna", "first"), nombre=("nombre", "first"),
        cuerpo=("cuerpo_agua", "first"), lat=("latitud", "first"), lon=("longitud", "first"),
    ).reset_index()
    g["cuerpo"] = g.cuerpo.replace(NORM_CUERPO)
    g["id_estacion"] = g.cod_estacion.replace(UNIFICAR)
    g["letra"] = g.cod_estacion.str.split("-").str[1].str.strip()

    # id_sitio: unión de estaciones con mismo (cuerpo, nombre) o mismas coordenadas
    padre = list(range(len(g)))

    def raiz(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i

    for llave in (["cuerpo", "nombre"], ["lat", "lon"]):
        for _, idx in g.groupby(llave).groups.items():
            idx = list(idx)
            for j in idx[1:]:
                padre[raiz(j)] = raiz(idx[0])
    g["_g"] = [raiz(i) for i in range(len(g))]
    rep = g.groupby("_g").apply(lambda x: x.sort_values(["cuerpo", "nombre"]).iloc[0], include_groups=False)
    g["id_sitio"] = g._g.map(lambda k: f"{_slug(rep.loc[k, 'cuerpo'])}__{_slug(rep.loc[k, 'nombre'])}")

    ts = g.nombre.map(tipo_sitio)
    g["tipo_sitio"] = ts.str[0]
    g["tipo_sitio_origen"] = ts.str[1]
    g["macrozona"] = g.region.map(MACROZONA)
    g.loc[g.cuerpo == "ISLA DE PASCUA", "macrozona"] = "insular"
    g.loc[g.lat.astype(float) < -60, "macrozona"] = "antartica"
    assert g.macrozona.notna().all()
    g["tipo_cuerpo"] = g.cuerpo.map(tipo_cuerpo)
    g["grupo_validacion"] = g.cuerpo.where(~g.cuerpo.isin(["VALPARAISO", "PLAYA ANCHA"]), "VALPARAISO-PLAYA ANCHA")
    g["zona_sacrificio"] = g.comuna.isin(ZONAS_SACRIFICIO)
    g["precision_coord"] = [min(_decimales(a), _decimales(b)) for a, b in zip(g.lat, g.lon)]
    g["coord_dudosa"] = g.cod_estacion.isin(COORD_DUDOSA) | (g.precision_coord <= 2)
    cols = ["cod_estacion", "id_estacion", "id_sitio", "letra", "tipo_sitio", "tipo_sitio_origen",
            "macrozona", "tipo_cuerpo", "grupo_validacion", "zona_sacrificio", "coord_dudosa",
            "precision_coord"]
    return g[cols]


def main() -> None:
    df = leer_original(CRUDO)
    par = df.drop_duplicates("parametro")[["parametro", "indicador"]]
    parametros = pd.DataFrame([proponer_parametro(p, i) for p, i in zip(par.parametro, par.indicador)])
    parametros = parametros.sort_values("parametro").reset_index(drop=True)
    estaciones = construir_estaciones(df).sort_values("cod_estacion").reset_index(drop=True)
    CATALOGOS.mkdir(exist_ok=True)
    parametros.to_csv(CATALOGOS / "parametros.csv", index=False, encoding="utf-8")
    estaciones.to_csv(CATALOGOS / "estaciones.csv", index=False, encoding="utf-8")
    print(f"parametros.csv: {len(parametros)} filas; estaciones.csv: {len(estaciones)} filas")
    print(estaciones.groupby(["tipo_sitio", "tipo_sitio_origen"]).size().to_string())


if __name__ == "__main__":
    main()
