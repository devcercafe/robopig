import os
import glob
import pandas as pd
import mysql.connector
from mysql.connector import Error as MySQLError
from selenium import webdriver
from selenium.webdriver.common.by import By
# Importar Options para cada navegador
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    ElementNotInteractableException,
    NoSuchFrameException,
    WebDriverException
)
from datetime import datetime, timedelta
import time
import uuid
import tempfile
import shutil
import logging

# --- Configuración General ---
BROWSER_TO_USE = "chrome"
DOWNLOAD_DIR = os.path.abspath("./descarga_rpa")
LOG_DIR = os.path.abspath("./logs_rpa")
LOG_FILE_NAME = f"rpa_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

if not os.path.exists(DOWNLOAD_DIR):
    try: os.makedirs(DOWNLOAD_DIR)
    except OSError as e: import sys; sys.stdout.write(f"Error creando dir de descarga: {e}\n"); exit()

if not os.path.exists(LOG_DIR):
    try: os.makedirs(LOG_DIR)
    except OSError as e: import sys; sys.stdout.write(f"Error creando dir de logs: {e}\n");

LOG_FILE_PATH = os.path.join(LOG_DIR, LOG_FILE_NAME)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE_PATH, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
_original_print = print
def print_and_log(message=""):
    logging.info(str(message))
print = print_and_log

if os.path.exists(DOWNLOAD_DIR): print(f"Directorio de descarga CREADO o YA EXISTÍA: {DOWNLOAD_DIR}")
if os.path.exists(LOG_DIR): print(f"Directorio de logs CREADO o YA EXISTÍA: {LOG_DIR}")

DB_CONFIG = {
    'host': 'Product_host',
    'user': 'USER',
    'password': 'password',
    'database': 'Data_base',
    'port': 3306,
    'charset': 'utf8mb4',
    'autocommit': True,
}


LOGIN_URL = "https://app.oinc.com.co/Vistas/Privado/Login.aspx"
SERVER_IP = "170.249.199.115"
USER = "816003954"; PASSWORD = "816003954"
LOGIN_USER_ID = "_Usuario-inputEl"; LOGIN_PASS_ID = "_Password-inputEl"; LOGIN_BUTTON_ID = "Button1-btnEl"
INFORMES_CLIENTES_XPATH = "//span[text()='Informes Clientes']"; IFRAME_INFORMES_CLIENTES_ID = "component-1037"
TRAZABILIDAD_TAB_ID = "tab-1343"; FECHA_INICIAL_ID = "DFtrazabilidadFinicial-inputEl"
FECHA_FINAL_ID = "DFtrazabilidadFfinal-inputEl"; BUSCAR_BUTTON_ID = "ctl250"; EXPORTAR_BUTTON_ID = "BtrazabilidadDescargar"
MAP_INGRESO = {
    'mes': 'Mes', 'año': 'Año', 'semana': 'Semana', 'lote': 'Lote', 'lote_cod_canal': 'Lote Cod. Canal',
    'f_ingreso': 'F. Ingreso', 'solicitante': 'Solicitante', 'propietario': 'Propietario', 'granja': 'Granja',
    'rem_granja': 'Rem. Granja', 'rem_solicitante': 'Rem. Solicitante', 'mun_granja': 'Mun. Granja',
    'guia_ica': 'Guia ICA', 'verificacion_ica': 'Verificación ICA',
    'laboratorio_ic': 'Laboratorio IC', 'registro_ic': 'Registro IC', 'cod_canal': 'Cod. Canal',
    'genero': 'Genero', 'prom_peso_pie': 'PROM. Peso Pie', 'observacion': 'Observación'
}
MAP_BENEFICIO = {
    'mes': 'Mes', 'año': 'Año', 'semana': 'Semana', 'lote': 'Lote', 'lote_turno_beneficio': 'Lote Turno Beneficio',
    'lote_cod_canal': 'Lote Cod. Canal', 'fase': 'Fase', 'f_ingreso': 'F. Ingreso',
    'f_beneficio': 'F. Beneficio', 'f_vencimiento': 'F. Vencimiento', 'solicitante': 'Solicitante',
    'propietario': 'Propietario', 'granja': 'Granja', 'rem_solicitante': 'Rem. Solicitante',
    'mun_granja': 'Mun. Granja', 'guia_ica': 'Guia ICA', 'verificacion_ica': 'Verificación ICA',
    'laboratorio_ic': 'Laboratorio IC', 'registro_ic': 'Registro IC', 'turno_beneficio': 'Turno Beneficio',
    'cod_canal': 'Cod. Canal', 'presentacion': 'Presentación', 'c_caliente': 'C. Caliente',
    'grasa_dorsal': 'Grasa Dorsal(mm)', 'rto_pcc': '%RTO.PCC', 'c_fria': 'C. Fria',
    'rto_pcf': '%RTO. PCF', 'clasificacion': 'Clasificación', 'merma': 'Merma',
    'magro': 'Magro', 'cava': 'Cava', 'tiempo_cava': 'Timpo Cava',
    'clas_seurop': 'Clas. SEUROP', 'clase_abc': 'Clas. ABC',
    'factura_beneficio': 'Factura Beneficio', 'observacion': 'Observación'
}
MAP_DESPACHO = {
    'mes': 'Mes', 'año': 'Año', 'semana': 'Semana', 'lote': 'Lote', 'lote_cod_canal': 'Lote Cod. Canal',
    'fase': 'Fase', 'f_ingreso': 'F. Ingreso', 'solicitante': 'Solicitante', 'propietario': 'Propietario',
    'granja': 'Granja', 'rem_solicitante': 'Rem. Solicitante', 'c_fria': 'C. Fria',
    'clas_abc': 'Clas. ABC', 'f_remision': 'F. Remisión', 'destino_cliente': 'Destino Cliente',
    'destino_remision': 'Destino Remisión', 'direccion_remision': 'Dirección Remisión',
    'municipio_destino': 'Municipio Destino', 'departamento_destino': 'Departamento Destino',
    'remision': 'Remision', 'tipo_remision': 'Tipo Remision', 'g_invima': 'G. Invima',
    'placa_furgon': 'Placa Furgon', 'observacion': 'Observación'
}

print(f"Configurando e iniciando el navegador: {BROWSER_TO_USE}")
driver = None
user_data_dir_path = None
common_prefs = {
    "download.default_directory": DOWNLOAD_DIR, "download.prompt_for_download": False,
    "directory_upgrade": True, "safebrowsing.enabled": False,
    "safebrowsing.download_protection.enabled": False,
    "profile.default_content_setting_values.automatic_downloads": 1
}
# common_args = ["--disable-web-security", "--allow-running-insecure-content"] # Para ver el navegador
common_args = ["--disable-web-security", "--allow-running-insecure-content", "--headless"] # Para ejecución automática

try:
    if BROWSER_TO_USE.lower() == "chrome":
        chrome_options = ChromeOptions(); chrome_options.add_experimental_option("excludeSwitches", ["enable-logging"])
        chrome_options.add_experimental_option("prefs", common_prefs);
        for arg in common_args: chrome_options.add_argument(arg)
        chrome_options.add_argument(f"--unsafely-treat-insecure-origin-as-secure=http://{SERVER_IP}")
        # Para headless, a veces es necesario especificar el tamaño de la ventana
        if "--headless" in common_args:
            chrome_options.add_argument("--window-size=1920,1080")
        user_data_dir_path = tempfile.mkdtemp(); print(f"  Usando dir temporal: {user_data_dir_path}")
        chrome_options.add_argument(f"--user-data-dir={user_data_dir_path}")
        driver = webdriver.Chrome(options=chrome_options)
    elif BROWSER_TO_USE.lower() == "firefox":
        firefox_options = FirefoxOptions();
        firefox_options.set_preference("browser.download.folderList", 2)
        firefox_options.set_preference("browser.download.manager.showWhenStarting", False)
        firefox_options.set_preference("browser.download.dir", DOWNLOAD_DIR)
        firefox_options.set_preference("browser.helperApps.neverAsk.saveToDisk", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/octet-stream")
        for arg in common_args: firefox_options.add_argument(arg)
        if "--headless" in common_args:
             firefox_options.add_argument("-width=1920")
             firefox_options.add_argument("-height=1080")
        driver = webdriver.Firefox(options=firefox_options)
    elif BROWSER_TO_USE.lower() == "edge":
        edge_options = EdgeOptions();
        edge_options.add_experimental_option("prefs", common_prefs)
        for arg in common_args: edge_options.add_argument(arg)
        if "--headless" in common_args: # Edge es Chromium
            edge_options.add_argument("--window-size=1920,1080")
        edge_options.add_argument(f"--unsafely-treat-insecure-origin-as-secure=http://{SERVER_IP}")
        user_data_dir_path = tempfile.mkdtemp(); print(f"  Usando dir temporal: {user_data_dir_path}")
        edge_options.add_argument(f"--user-data-dir={user_data_dir_path}")
        driver = webdriver.Edge(options=edge_options)
    else: print(f"Navegador '{BROWSER_TO_USE}' no soportado."); exit()
except WebDriverException as e: print(f"Error al iniciar {BROWSER_TO_USE}: {e}"); exit()
except Exception as e: print(f"Error inesperado driver: {e}"); exit()

if driver is None: print("No se pudo inicializar WebDriver."); exit()
print(f"Navegador {BROWSER_TO_USE} iniciado.")
if "--headless" not in common_args:
    driver.maximize_window()

def take_screenshot(driver, name_prefix):
    if driver is None:
        print(f"Driver no disponible, no se puede tomar screenshot '{name_prefix}'.")
        return
    # Permitir screenshots en headless para depuración si el driver lo soporta
    # if "--headless" in common_args and BROWSER_TO_USE.lower() != "firefox":
    #     print(f"Modo headless (no Firefox): Screenshot '{name_prefix}' omitido.")
    #     return
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(DOWNLOAD_DIR, f"{name_prefix}_{timestamp}.png")
    try:
        _ = driver.window_handles # Chequeo rápido si el driver está vivo
        driver.save_screenshot(filename); print(f"Screenshot guardado: {filename}")
    except Exception as e: print(f"No se pudo guardar screenshot '{filename}': {e}")

def safe_find_and_set_value_js(driver, locator_id, value_str):
    print(f"Esperando campo (ID: {locator_id})...")
    try:
        element = WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.ID, locator_id)))
        print(f"Set JS (ID: {locator_id}) -> '{value_str}'")
        driver.execute_script(f"arguments[0].value='{value_str}';", element)
        time.sleep(0.3)
        actual_value = driver.execute_script("return arguments[0].value;", element)
        if actual_value == value_str: print(f"  OK: Valor establecido."); return True
        else: print(f"  ERROR JS: Valor no coincide. Actual: '{actual_value}' vs Esperado: '{value_str}'"); return False
    except Exception as e_js: print(f"  ERROR JS para ID {locator_id}: {e_js}"); return False

def find_latest_downloaded_file(download_dir, extension=".xlsx"):
    try:
        list_of_files = glob.glob(os.path.join(download_dir, '*' + extension))
        if not list_of_files: return None
        latest_file = max(list_of_files, key=os.path.getctime)
        return latest_file
    except Exception as e: print(f"Error buscando archivo: {e}"); return None

print(f"Iniciando flujo principal. Log en: {LOG_FILE_PATH}")
informes_clientes_iframe_switched = False
latest_download_path = None
connection = None
cursor = None
summary_lines = []

try:
    driver.get(LOGIN_URL); print("Iniciando sesión...")
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, LOGIN_USER_ID))).send_keys(USER)
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, LOGIN_PASS_ID))).send_keys(PASSWORD)
    WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, LOGIN_BUTTON_ID))).click()
    print("Login exitoso."); time.sleep(1); print("Clic en 'Informes Clientes'...")
    WebDriverWait(driver, 20).until(EC.element_to_be_clickable((By.XPATH, INFORMES_CLIENTES_XPATH))).click()
    print("'Informes Clientes' clickeado."); time.sleep(1.5); print(f"Cambiando iframe (ID: {IFRAME_INFORMES_CLIENTES_ID})...")
    WebDriverWait(driver, 15).until(EC.frame_to_be_available_and_switch_to_it((By.ID, IFRAME_INFORMES_CLIENTES_ID)))
    print("Cambiado al iframe principal."); informes_clientes_iframe_switched = True
    print("Activando 'Trazabilidad'...");
    trazabilidad_tab_element = WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.ID, TRAZABILIDAD_TAB_ID)))
    driver.execute_script("arguments[0].scrollIntoView(true); arguments[0].click();", trazabilidad_tab_element)
    print("  Clic JS ejecutado."); time.sleep(2.5)
    if 'x-tab-active' not in driver.find_element(By.ID, TRAZABILIDAD_TAB_ID).get_attribute("class"):
        take_screenshot(driver, "error_trazabilidad_no_activa")
        raise Exception(f"Fallo al activar pestaña {TRAZABILIDAD_TAB_ID}.")
    print("  Pestaña Trazabilidad ACTIVADA."); print("Rellenando fechas...")
    hoy = datetime.now(); 
    fecha_inicio_dt = hoy - timedelta(days=12)
    fecha_inicio_str = fecha_inicio_dt.strftime('%d/%m/%Y')
    fecha_fin_str = hoy.strftime('%d/%m/%Y')
    # fecha_inicio_dt = hoy - timedelta(days=12)
    # fecha_inicio_str = fecha_inicio_dt ; fecha_fin_str =hoy 
    print(f"  Fechas: {fecha_inicio_str} - {fecha_fin_str}")
    if not safe_find_and_set_value_js(driver, FECHA_INICIAL_ID, fecha_inicio_str): raise Exception(f"Fallo setear {FECHA_INICIAL_ID}")
    time.sleep(0.5)
    if not safe_find_and_set_value_js(driver, FECHA_FINAL_ID, fecha_fin_str): raise Exception(f"Fallo setear {FECHA_FINAL_ID}")
    time.sleep(10)  # Pausa adicional antes de hacer clic

    time.sleep(20); print(f"Clic en buscar (ID: {BUSCAR_BUTTON_ID})...")
    WebDriverWait(driver, 30).until(EC.element_to_be_clickable((By.ID, BUSCAR_BUTTON_ID))).click()
    print("Botón Buscar clickeado."); print("Esperando resultados y presencia del botón Exportar...");

    # ----- CAMBIO: Espera dinámica para el botón de exportar -----
    try:
        WebDriverWait(driver, 80).until( # Esperar hasta 60 segundos para que aparezca
            EC.presence_of_element_located((By.ID, EXPORTAR_BUTTON_ID))
        )
        print("Botón de exportar detectado en el DOM.")
    except TimeoutException:
        print(f"ERROR: El botón de exportar (ID: {EXPORTAR_BUTTON_ID}) no apareció en el DOM después de 60s de la búsqueda.")
        take_screenshot(driver, "error_exportar_no_presente_DOM")
        raise
    time.sleep(10)  # Pausa adicional antes de hacer clic
    # Pequeña pausa adicional por si hay alguna animación o carga tardía después de la presencia
    time.sleep(20) 
    take_screenshot(driver, "antes_clic_exportar") # Screenshot para ver estado antes del clic
    print(f"Intentando clic en descargar (ID: {EXPORTAR_BUTTON_ID})...")
    WebDriverWait(driver, 35).until(
        EC.element_to_be_clickable((By.ID, EXPORTAR_BUTTON_ID))
    ).click()
    print("Clic en exportar realizado.")
    # ----- FIN CAMBIO -----

    download_wait_time = 120; print(f"Esperando descarga...")
    start_time_download = time.time(); time_elapsed = 0
    file_found_and_stable = False
    while time_elapsed < download_wait_time:
        latest_download_path = find_latest_downloaded_file(DOWNLOAD_DIR, ".xlsx")
        if latest_download_path:
             file_mod_time = os.path.getmtime(latest_download_path)
             file_size = os.path.getsize(latest_download_path)
             if file_mod_time > start_time_download - 5 and file_size > 0:
                  if not latest_download_path.endswith(('.part', '.crdownload', '.tmp')):
                       time.sleep(3)
                       current_size = os.path.getsize(latest_download_path)
                       if current_size == file_size and current_size > 0: # Asegurar que el tamaño es el mismo y no cero
                           print(f"\nArchivo descargado y estable: {os.path.basename(latest_download_path)} (Tamaño: {current_size} bytes)")
                           file_found_and_stable = True; break
                       else:
                           file_size = current_size
                           print(f"  Descarga en progreso o tamaño cambió, actual: {file_size} bytes...", end='\r')
        time.sleep(1); time_elapsed = time.time() - start_time_download
        if int(time_elapsed) % 5 == 0 or time_elapsed < 2:
            print(f"  Esperando descarga... ({int(time_elapsed)}s / {download_wait_time}s)")

    if not file_found_and_stable:
        take_screenshot(driver, "error_descarga_no_estable")
        raise FileNotFoundError(f"Archivo Excel descargado no encontrado o no estable después de {download_wait_time}s.")
    print("Descarga Selenium OK.")

    print(f"\n--- Procesando archivo: {os.path.basename(latest_download_path)} ---")
    try:
        print("Leyendo Excel...")
        header_row_index = 2
        df = pd.read_excel(latest_download_path, header=header_row_index, dtype=str)
        df.dropna(axis=0, how='all', inplace=True)
        df = df.where(pd.notnull(df), None)
        print(f"Archivo leído. {len(df)} filas datos.")
        df.columns = df.columns.str.strip()
        print(f"Columnas leídas: {list(df.columns)}")
        excel_lote_cod_canal_col = 'Lote Cod. Canal'
        if excel_lote_cod_canal_col not in df.columns: raise ValueError(f"Columna clave '{excel_lote_cod_canal_col}' no encontrada.")
        excel_col_f_remision_name = MAP_DESPACHO.get('f_remision')
        if not excel_col_f_remision_name: print("ADVERTENCIA: Mapeo 'f_remision' no encontrado en MAP_DESPACHO.")

        print("Conectando a MySQL...")
        connection = mysql.connector.connect(**DB_CONFIG)
        cursor = connection.cursor()
        print("Conexión MySQL OK (autocommit=True).")
        inserted_count = 0; skipped_count_ing = 0; skipped_count_ben = 0; skipped_count_des = 0; error_count = 0; processed_rows = 0
        print("Procesando filas e insertando...")
        for index, row in df.iterrows():
            processed_rows += 1
            lote_cod_canal = row.get(excel_lote_cod_canal_col)
            if lote_cod_canal is None or pd.isna(lote_cod_canal) or str(lote_cod_canal).strip() == "":
                print(f"  Fila Excel {index + header_row_index + 1}: SALTANDO FILA: '{excel_lote_cod_canal_col}' vacío.")
                skipped_count_ing += 1; skipped_count_ben += 1; skipped_count_des += 1; continue
            lote_cod_canal_str = str(lote_cod_canal).strip()
            current_timestamp = datetime.now(); row_guid = str(uuid.uuid4())
            row_inserted_at_least_once = False;
            # INGRESO
            table_name = 'ingreso'
            try:
                cursor.execute(f"SELECT COUNT(*) FROM {table_name} WHERE lote_cod_canal = %s", (lote_cod_canal_str,))
                if cursor.fetchone()[0] == 0:
                    cols, vals_to_run = [], []
                    for db_col, excel_col in MAP_INGRESO.items():
                        if excel_col and excel_col in df.columns: cols.append(db_col); vals_to_run.append(row.get(excel_col))
                        elif excel_col: print(f"    Warn Fila {index+1} {table_name}: Col Excel '{excel_col}' (->'{db_col}') NO ENCONTRADA. NULL."); cols.append(db_col); vals_to_run.append(None)
                    cols.extend(['fechadatos', 'guid']); vals_to_run.extend([current_timestamp, row_guid])
                    cursor.execute(f"INSERT INTO {table_name} ({', '.join(cols)}) VALUES ({', '.join(['%s']*len(cols))})", tuple(vals_to_run))
                    row_inserted_at_least_once = True
                else: skipped_count_ing += 1
            except MySQLError as e: print(f"    ERROR MySQL '{table_name}' Lote {lote_cod_canal_str}: {e}"); error_count += 1
            except Exception as e: print(f"    ERROR General '{table_name}' Lote {lote_cod_canal_str}: {e}"); error_count += 1
            # BENEFICIO
            table_name = 'beneficio_rendimiento'
            try:
                cursor.execute(f"SELECT COUNT(*) FROM {table_name} WHERE lote_cod_canal = %s", (lote_cod_canal_str,))
                if cursor.fetchone()[0] == 0:
                    cols, vals_to_run = [], []
                    for db_col, excel_col in MAP_BENEFICIO.items():
                        if excel_col and excel_col in df.columns: cols.append(db_col); vals_to_run.append(row.get(excel_col))
                        elif excel_col: print(f"    Warn Fila {index+1} {table_name}: Col Excel '{excel_col}' (->'{db_col}') NO ENCONTRADA. NULL."); cols.append(db_col); vals_to_run.append(None)
                    cols.extend(['fechadatos', 'guid']); vals_to_run.extend([current_timestamp, row_guid])
                    cursor.execute(f"INSERT INTO {table_name} ({', '.join(cols)}) VALUES ({', '.join(['%s']*len(cols))})", tuple(vals_to_run))
                    row_inserted_at_least_once = True
                else: skipped_count_ben += 1
            except MySQLError as e: print(f"    ERROR MySQL '{table_name}' Lote {lote_cod_canal_str}: {e}"); error_count += 1
            except Exception as e: print(f"    ERROR General '{table_name}' Lote {lote_cod_canal_str}: {e}"); error_count += 1
            # DESPACHO
            table_name = 'despacho'
            try:
                f_remision_value = row.get(excel_col_f_remision_name) if excel_col_f_remision_name and excel_col_f_remision_name in df.columns else None
                if excel_col_f_remision_name and excel_col_f_remision_name not in df.columns:
                    print(f"    Advertencia Fila {index+1} {table_name}: Col F.Remisión '{excel_col_f_remision_name}' no encontrada en el Excel.")
                if not excel_col_f_remision_name or f_remision_value is None or pd.isna(f_remision_value) or str(f_remision_value).strip() == "":
                    skipped_count_des += 1
                else:
                    cursor.execute(f"SELECT COUNT(*) FROM {table_name} WHERE lote_cod_canal = %s", (lote_cod_canal_str,))
                    if cursor.fetchone()[0] == 0:
                        cols, vals_to_run = [], []
                        for db_col, excel_col in MAP_DESPACHO.items():
                            if excel_col and excel_col in df.columns: cols.append(db_col); vals_to_run.append(row.get(excel_col))
                            elif excel_col: print(f"    Warn Fila {index+1} {table_name}: Col Excel '{excel_col}' (->'{db_col}') NO ENCONTRADA. NULL."); cols.append(db_col); vals_to_run.append(None)
                        cols.extend(['fechadatos', 'guid']); vals_to_run.extend([current_timestamp, row_guid])
                        cursor.execute(f"INSERT INTO {table_name} ({', '.join(cols)}) VALUES ({', '.join(['%s']*len(cols))})", tuple(vals_to_run))
                        row_inserted_at_least_once = True
                    else: skipped_count_des += 1
            except MySQLError as e: print(f"    ERROR MySQL '{table_name}' Lote {lote_cod_canal_str}: {e}"); error_count += 1
            except Exception as e: print(f"    ERROR General '{table_name}' Lote {lote_cod_canal_str}: {e}"); error_count += 1
            if row_inserted_at_least_once: inserted_count +=1
        print(f"Procesamiento de {processed_rows} filas de Excel completado.")
        summary_lines.append("\n--- Resumen Procesamiento DB ---")
        summary_lines.append(f"Archivo Excel procesado: {os.path.basename(latest_download_path if latest_download_path else 'N/A')}")
        summary_lines.append(f"Filas procesadas del Excel: {processed_rows}")
        summary_lines.append(f"Registros (basados en Lote Cod. Canal) con al menos una inserción OK: {inserted_count}")
        summary_lines.append(f"Inserciones SKIP (dup/vacio): Ingreso={skipped_count_ing}, Beneficio={skipped_count_ben}, Despacho={skipped_count_des}")
        summary_lines.append(f"Errores durante intentos de inserción: {error_count}")
        for line in summary_lines: print(line)
    except MySQLError as db_error: print(f"Error Conexión/DB: {db_error}"); summary_lines.append(f"Error Conexión/DB: {db_error}")
    except FileNotFoundError: print("Procesamiento detenido: no se encontró archivo Excel."); summary_lines.append("Procesamiento detenido: no se encontró archivo Excel.")
    except ValueError as val_err: print(f"Error Validación/Lectura Excel: {val_err}"); summary_lines.append(f"Error Validación/Lectura Excel: {val_err}")
    except Exception as proc_error: print(f"Error durante procesamiento archivo/DB: {proc_error}"); summary_lines.append(f"Error durante procesamiento archivo/DB: {proc_error}")
    finally:
        if cursor: cursor.close(); print("Cursor MySQL cerrado.")
        if connection and connection.is_connected(): connection.close(); print("Conexión MySQL cerrada.")
except Exception as e:
    print(f"\n--- ERROR GENERAL ENCONTRADO ---")
    print(f"Error: {type(e).__name__}: {e}")
    summary_lines.append(f"\n--- ERROR GENERAL ENCONTRADO ---")
    summary_lines.append(f"Error: {type(e).__name__}: {e}")
    if 'driver' in locals() and driver: take_screenshot(driver, f"error_script_{BROWSER_TO_USE}")
finally:
    summary_already_printed = any("--- Resumen Procesamiento DB ---" in line for line in summary_lines)
    error_already_logged_in_summary = any("--- ERROR GENERAL ENCONTRADO ---" in line for line in summary_lines)
    if not summary_already_printed and not error_already_logged_in_summary and summary_lines:
        print("\n--- Resumen Adicional de Ejecución (posiblemente incompleta) ---")
        for line in summary_lines: print(line)
    elif not summary_lines: print("\nEl script finalizó prematuramente o con un error antes de generar un resumen detallado.")
    print("\nLimpiando y cerrando...")
    if 'driver' in locals() and driver:
        try:
            driver.switch_to.default_content(); print("  Contexto cambiado a default_content.")
        except WebDriverException as e_ctx: print(f"  Advertencia al cambiar a default_content: {e_ctx}")
        except Exception: pass
        time.sleep(1)
        try: driver.quit(); print(f"  Navegador {BROWSER_TO_USE} cerrado.")
        except Exception as e_quit: print(f"  Error al cerrar navegador: {e_quit}")
    else: print("  Driver no inicializado o ya cerrado.")
    if user_data_dir_path and os.path.exists(user_data_dir_path):
        try: print(f"  Limpiando dir temporal: {user_data_dir_path}"); shutil.rmtree(user_data_dir_path, ignore_errors=True); print("  Dir temporal limpiado.")
        except Exception as e_clean: print(f"  Advertencia: No se pudo limpiar dir temporal: {e_clean}")
print(f"--- Fin Completo del Script. Log disponible en: {LOG_FILE_PATH} ---")
