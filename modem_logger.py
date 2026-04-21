import os
import time
import datetime
import glob
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service as FirefoxService
from webdriver_manager.firefox import GeckoDriverManager

load_dotenv()

MODEM_URL = os.environ.get('MODEM_URL', 'https://192.168.100.1/DocsisOffline.htm')
MODEM_PASSWORD = os.environ.get('MODEM_PASSWORD', '')
POLL_INTERVAL_MINUTES = float(os.environ.get('POLL_INTERVAL_MINUTES', '5'))

LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)

def run():
    print(f"Starting Modem Logger (Selenium Firefox). Polling every {POLL_INTERVAL_MINUTES} minutes.")
    print(f"Logging folder: {LOG_DIR}")

    # Set up Firefox profile for silent downloads
    options = Options()
    options.add_argument('--headless')
    
    # Configure Auto-Download to bypass standard OS dialog prompts
    options.set_preference("browser.download.folderList", 2)
    options.set_preference("browser.download.manager.showWhenStarting", False)
    options.set_preference("browser.download.dir", LOG_DIR)
    options.set_preference("browser.helperApps.neverAsk.saveToDisk", "text/plain")

    # Locate Native Firefox Geckodriver via webdriver-manager
    service = FirefoxService(GeckoDriverManager().install())
    
    while True:
        current_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        print(f"\n[{current_time}] Checking modem status...")
        
        driver = None
        try:
            driver = webdriver.Firefox(service=service, options=options)
            # Timeouts
            driver.set_page_load_timeout(60)
            wait = WebDriverWait(driver, 30)

            LOGIN_URL = MODEM_URL.replace('/DocsisOffline.htm', '/Login.htm')
            print(f"  [DEBUG] Navigating to {LOGIN_URL}")
            driver.get(LOGIN_URL)
            
            # Form Login
            try:
                # wait specifically for a shorter period for the password field in case they don't have one
                pw_input = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, 'input[type="password"]'))
                )
                if MODEM_PASSWORD:
                    print("  [DEBUG] Entering password...")
                    pw_input.clear()
                    pw_input.send_keys(MODEM_PASSWORD)
                    from selenium.webdriver.common.keys import Keys
                    pw_input.send_keys(Keys.RETURN)
                    
                    # Wait arbitrarily for redirect payload to process
                    time.sleep(5)
            except Exception as e:
                print("  [DEBUG] No password form or login bypassed.")
                pass
                
            print(f"  [DEBUG] Navigating directly to target data page: {MODEM_URL}")
            driver.get(MODEM_URL)
            
            print("  [DEBUG] Waiting for #action_Refresh to be visible...")
            refresh_btn = wait.until(EC.element_to_be_clickable((By.ID, "action_Refresh")))
            
            refresh_btn.click()
            print("Clicked refresh. Waiting 10 seconds for modem to gather fresh data...")
            time.sleep(10)
            
            print("Triggering download...")
            # Note the existing CableInfo counts so we know strictly when a new one drops
            existing_files = set(glob.glob(os.path.join(LOG_DIR, "CableInfo*txt")))

            save_btn = wait.until(EC.element_to_be_clickable((By.ID, "action_Save")))
            save_btn.click()
            
            # Selenium doesn't magically intercept downloads like Playwright.
            # We must wait for the file to appear in the OS tracking it with glob.
            print("  [DEBUG] Waiting for file to physically download to disk...")
            downloaded_file = None
            for _ in range(45):
                time.sleep(1)
                current_files = set(glob.glob(os.path.join(LOG_DIR, "CableInfo*txt")))
                new_files = current_files - existing_files
                
                # Filter out active part files that Firefox might be downloading (.part)
                if new_files:
                    potential_file = list(new_files)[0]
                    if not potential_file.endswith('.part'):
                        downloaded_file = potential_file
                        break

            if not downloaded_file:
                raise Exception("File never wrote to disk! Download failed or timed out.")
                
            filename = f"CableInfo_{timestamp}.txt"
            filepath = os.path.join(LOG_DIR, filename)
            
            # The Netgear router explicitly forces the download name to "CableInfo.txt". 
            # We rename it to our strictly managed timestamp version instantly.
            os.rename(downloaded_file, filepath)

            # Append the online status boolean to the file
            with open(filepath, 'a') as f:
                f.write(f"\nTime: {current_time}\n")
                f.write("modem_online: yes\n")
            
            print(f"Modem ONLINE. Data saved to: {filename}")

        except Exception as e:
            print(f"[!] Modem appears OFFLINE or an error occurred: {e}")
            
            try:
                if driver:
                    debug_img = os.path.join(LOG_DIR, f"DEBUG_ERROR_{timestamp}.png")
                    driver.save_screenshot(debug_img)
                    print(f"  [DEBUG] See browser screenshot at: {debug_img}")
            except Exception:
                pass
            
            filename_offline = f"CableInfo_OFFLINE_{timestamp}.txt"
            filepath_offline = os.path.join(LOG_DIR, filename_offline)
            
            with open(filepath_offline, 'w') as f:
                f.write(f"Time: {current_time}\n")
                f.write("modem_online: no\n")
                
            print(f"Logged OFFLINE status to: {filename_offline}")
            
        finally:
            if driver:
                driver.quit()
        
        print(f"Sleeping for {POLL_INTERVAL_MINUTES} minutes...")
        time.sleep(POLL_INTERVAL_MINUTES * 60)

if __name__ == '__main__':
    try:
        run()
    except KeyboardInterrupt:
        print("\nLogger stopped safely.")
