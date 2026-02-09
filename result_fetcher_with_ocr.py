#!/usr/bin/env python3
"""
Automated Exam Result Fetcher with OCR Captcha Solver
University of Pune Result Portal - Optimized for S.E.(2019 CREDIT PAT.) WINTER SESSION 2025
For security research and captcha testing purposes
"""

import time
import logging
from datetime import datetime
from pathlib import Path
import sys
import re
import os

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import TimeoutException, NoSuchElementException
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
except ImportError:
    print("ERROR: Selenium not installed. Please run: pip install selenium")
    sys.exit(1)

try:
    import pytesseract
    from PIL import Image
    import cv2
    import numpy as np
except ImportError:
    print("ERROR: OCR libraries not installed. Please run:")
    print("pip install pytesseract pillow opencv-python")
    print("\nAlso install Tesseract-OCR:")
    print("Windows: https://github.com/UB-Mannheim/tesseract/wiki")
    print("Mac: brew install tesseract")
    print("Linux: sudo apt-get install tesseract-ocr")
    sys.exit(1)

# ============================================================================
# CONFIGURATION - Update these values
# ============================================================================
WEBSITE_URL = "https://onlineresults.unipune.ac.in/Result/Dashboard/Default"
TARGET_EXAM = "S.E.(2019 CREDIT PAT.) WINTER SESSION 2025"
SEAT_NUMBER = ""
MOTHER_NAME = ""
CHECK_INTERVAL = 300  # 5 minutes in seconds
DOWNLOAD_DIR = Path.home() / "Downloads" / "ExamResults"

# Tesseract path (Windows only - uncomment and update if needed)
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Try to set TESSDATA_PREFIX for Windows
logger = logging.getLogger(__name__)

import os
if sys.platform == 'win32':
    tesseract_paths = [
        r'C:\Program Files\Tesseract-OCR',
        r'C:\Program Files (x86)\Tesseract-OCR',
    ]
    for path in tesseract_paths:
        if os.path.exists(path):
            pytesseract.pytesseract.tesseract_cmd = os.path.join(path, 'tesseract.exe')
            os.environ['TESSDATA_PREFIX'] = os.path.join(path, 'tessdata')
            logger.info(f"Tesseract configured: {path}")
            break

# ============================================================================
# Setup logging
# ============================================================================
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
log_file = DOWNLOAD_DIR / f"result_fetcher_{datetime.now().strftime('%Y%m%d')}.log"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

# Fix Windows console encoding for emojis
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass



class CaptchaSolver:
    """OCR-based captcha solver optimized for University of Pune numeric captchas"""
    
    def __init__(self):
        self.captcha_dir = DOWNLOAD_DIR / "captcha_images"
        self.captcha_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Captcha images will be saved to: {self.captcha_dir}")
    
    def preprocess_image(self, image_path):
        """
        Advanced preprocessing for noisy captcha images
        Optimized for University of Pune captcha style with heavy noise
        """
        try:
            # Read image
            img = cv2.imread(str(image_path))
            
            if img is None:
                logger.error(f"Failed to read image: {image_path}")
                return image_path
            
            # Convert to grayscale
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Apply strong bilateral filter to reduce noise
            denoised = cv2.bilateralFilter(gray, 15, 75, 75)
            
            # Apply Gaussian blur to further reduce noise
            blurred = cv2.GaussianBlur(denoised, (5, 5), 0)
            
            # Use Otsu's thresholding for better separation
            _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Invert if background is dark
            if np.mean(thresh) < 127:
                thresh = cv2.bitwise_not(thresh)
            
            # Aggressive noise removal with morphological operations
            kernel = np.ones((3, 3), np.uint8)
            # Remove small black spots
            morph = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel, iterations=2)
            # Fill small white holes
            morph = cv2.morphologyEx(morph, cv2.MORPH_CLOSE, kernel, iterations=2)
            
            # Dilate slightly to make text bolder
            kernel_dilate = np.ones((2, 2), np.uint8)
            morph = cv2.dilate(morph, kernel_dilate, iterations=1)
            
            # Resize image significantly for better OCR (4x larger)
            height, width = morph.shape
            resized = cv2.resize(morph, (width * 4, height * 4), interpolation=cv2.INTER_CUBIC)
            
            # Apply sharpening
            kernel_sharpen = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
            sharpened = cv2.filter2D(resized, -1, kernel_sharpen)
            
            # Save preprocessed image
            processed_path = image_path.parent / f"{image_path.stem}_processed.png"
            cv2.imwrite(str(processed_path), sharpened)
            
            logger.info(f"Preprocessed captcha saved: {processed_path}")
            return processed_path
            
        except Exception as e:
            logger.error(f"Error preprocessing image: {e}")
            return image_path
    
    def solve_captcha(self, captcha_element):
        """
        Solve numeric captcha using OCR
        Returns the captcha text or None if failed
        """
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            screenshot_path = self.captcha_dir / f"captcha_{timestamp}.png"
            
            # Take screenshot of captcha element
            captcha_element.screenshot(str(screenshot_path))
            logger.info(f"Captcha screenshot saved: {screenshot_path}")
            
            # Preprocess the image
            processed_path = self.preprocess_image(screenshot_path)
            
            # Try multiple OCR configurations
            configs = [
                # Config 1: Digits only, treat as single line
                r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789',
                # Config 2: Digits only, treat as single word
                r'--oem 3 --psm 8 -c tessedit_char_whitelist=0123456789',
                # Config 3: Digits only, sparse text
                r'--oem 3 --psm 11 -c tessedit_char_whitelist=0123456789',
                # Config 4: Digits and similar-looking letters
                r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789OoIl',
            ]
            
            for i, config in enumerate(configs):
                try:
                    # Perform OCR
                    text = pytesseract.image_to_string(
                        Image.open(processed_path),
                        config=config
                    )
                    
                    # Clean the result - remove whitespace and special characters
                    captcha_text = re.sub(r'[^0-9]', '', text.strip())
                    
                    # Replace common OCR mistakes
                    # O -> 0, o -> 0, I -> 1, l -> 1
                    captcha_text = captcha_text.replace('O', '0').replace('o', '0')
                    captcha_text = captcha_text.replace('I', '1').replace('l', '1')
                    
                    if captcha_text and len(captcha_text) >= 5:  # Most captchas are 4+ chars
                        logger.info(f"[OK] Captcha solved with config {i+1}: '{captcha_text}' (from OCR: '{text.strip()}')")
                        return captcha_text
                    
                except Exception as e:
                    logger.debug(f"Config {i+1} failed: {e}")
                    continue
            
            # If all configs fail, try one more time with original image
            logger.warning("Trying with original image...")
            text = pytesseract.image_to_string(
                Image.open(screenshot_path),
                config=configs[0]
            )
            captcha_text = re.sub(r'[^0-9A-Za-z]', '', text.strip())
            
            if captcha_text:
                logger.info(f"[OK] Captcha solved (original): '{captcha_text}'")
                return captcha_text
            
            logger.error("Failed to solve captcha with all methods")
            return None
                    
        except Exception as e:
            logger.error(f"Error solving captcha: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None


class ResultFetcher:
    """Automated result fetcher for University of Pune"""
    
    def __init__(self):
        self.driver = None
        self.result_found = False
        self.captcha_solver = CaptchaSolver()
        
    def setup_driver(self):
        """Setup Chrome driver with download preferences"""
        try:
            chrome_options = Options()
            
            # Download preferences
            prefs = {
                "download.default_directory": str(DOWNLOAD_DIR),
                "download.prompt_for_download": False,
                "download.directory_upgrade": True,
                "plugins.always_open_pdf_externally": True,
                "safebrowsing.enabled": True,
                "profile.default_content_settings.popups": 0,
                "download.extensions_to_open": "applications/pdf"
            }
            chrome_options.add_experimental_option("prefs", prefs)
            
            # Browser options
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Uncomment to run headless (no browser window)
            # chrome_options.add_argument("--headless")
            
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.set_page_load_timeout(30)
            
            # Execute script to avoid detection
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            logger.info("Chrome driver initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to setup Chrome driver: {e}")
            logger.info("Make sure Chrome and ChromeDriver are installed")
            return False
    
    def check_result_available(self):
        """Check if the target exam result is available"""
        try:
            logger.info(f"Navigating to: {WEBSITE_URL}")
            self.driver.get(WEBSITE_URL)
            
            # Wait for the table to load
            wait = WebDriverWait(self.driver, 20)
            table = wait.until(
                EC.presence_of_element_located((By.TAG_NAME, "table"))
            )
            
            # Find all rows in the table
            rows = self.driver.find_elements(By.TAG_NAME, "tr")
            logger.info(f"Found {len(rows)} rows in the results table")
            
            # Search for target exam
            for row in rows:
                try:
                    # Get all cells in the row
                    cells = row.find_elements(By.TAG_NAME, "td")
                    
                    # Look through all cells for the exam name
                    for cell in cells:
                        cell_text = cell.text.strip()
                        
                        if TARGET_EXAM in cell_text:
                            logger.info(f"[OK] Found target exam: {cell_text}")
                            
                            # Find the "Go for Result" button in this row
                            # Try multiple selectors as the button might be <a>, <button>, or <input>
                            try:
                                # Method 1: Try as link
                                result_button = row.find_element(
                                    By.XPATH, 
                                    ".//a[contains(text(), 'Go for') or contains(@href, 'Result')]"
                                )
                                logger.info("[OK] Found 'Go for Result' button (link)")
                                return result_button
                            except NoSuchElementException:
                                pass
                            
                            try:
                                # Method 2: Try as button element
                                result_button = row.find_element(
                                    By.XPATH,
                                    ".//button[contains(text(), 'Go for') or contains(text(), 'Result')]"
                                )
                                logger.info("[OK] Found 'Go for Result' button (button)")
                                return result_button
                            except NoSuchElementException:
                                pass
                            
                            try:
                                # Method 3: Try to find any clickable element in the last cell
                                result_button = row.find_element(
                                    By.XPATH,
                                    ".//td[last()]//a | .//td[last()]//button"
                                )
                                logger.info(f"[OK] Found clickable element: {result_button.text}")
                                return result_button
                            except NoSuchElementException:
                                logger.warning("Found exam but 'Go for Result' button not found in this row")
                                continue
                            
                except Exception as e:
                    continue
            
            logger.info(f"Target exam '{TARGET_EXAM}' not found yet")
            return None
            
        except TimeoutException:
            logger.error("Timeout waiting for page to load")
            return None
        except Exception as e:
            logger.error(f"Error checking results: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    def fill_form_and_download(self, result_button):
        """Click result button, fill form, solve captcha, and download PDF"""
        max_captcha_attempts = 20
        
        for attempt in range(max_captcha_attempts):
            try:
                logger.info(f"\n--- Form Filling Attempt {attempt + 1}/{max_captcha_attempts} ---")
                
                # Click "Go for Result" button
                logger.info("Clicking 'Go for Result' button")
                result_button.click()
                
                # Wait longer for modal/popup to appear
                logger.info("Waiting for form modal to load...")
                time.sleep(3)
                
                # Take a debug screenshot to see what's on screen
                try:
                    debug_screenshot = DOWNLOAD_DIR / f"debug_form_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                    self.driver.save_screenshot(str(debug_screenshot))
                    logger.info(f"Debug screenshot saved: {debug_screenshot}")
                except:
                    pass
                
                # Wait for modal/form to appear with more flexible condition
                wait = WebDriverWait(self.driver, 20)
                
                # Try to wait for any input field to appear (indicates form is loaded)
                try:
                    wait.until(EC.presence_of_element_located((By.TAG_NAME, "input")))
                    logger.info("Form inputs detected, proceeding...")
                except TimeoutException:
                    logger.error("Form did not load - no input fields found")
                    raise
                
                # Find and fill seat number field - try multiple selectors
                logger.info(f"Filling in seat number: {SEAT_NUMBER}")
                seat_field = None
                
                # Try multiple ways to find the seat number field
                seat_selectors = [
                    "//input[@placeholder='Enter Seat No']",
                    "//input[contains(@placeholder, 'Seat')]",
                    "//input[contains(@id, 'seat') or contains(@id, 'Seat')]",
                    "//input[contains(@name, 'seat') or contains(@name, 'Seat')]",
                    "(//input[@type='text'])[1]",  # First text input as fallback
                ]
                
                for selector in seat_selectors:
                    try:
                        seat_field = self.driver.find_element(By.XPATH, selector)
                        logger.info(f"Found seat field with selector: {selector}")
                        break
                    except NoSuchElementException:
                        continue
                
                if not seat_field:
                    logger.error("Could not find seat number field with any selector")
                    raise NoSuchElementException("Seat number field not found")
                
                seat_field.clear()
                seat_field.send_keys(SEAT_NUMBER)
                time.sleep(0.5)
                
                # Find and fill mother's name field - try multiple selectors
                logger.info(f"Filling in mother's name: {MOTHER_NAME}")
                mother_field = None
                
                mother_selectors = [
                    "//input[@placeholder='Enter Mother Name']",
                    "//input[contains(@placeholder, 'Mother')]",
                    "//input[contains(@id, 'mother') or contains(@id, 'Mother')]",
                    "//input[contains(@name, 'mother') or contains(@name, 'Mother')]",
                    "(//input[@type='text'])[2]",  # Second text input as fallback
                ]
                
                for selector in mother_selectors:
                    try:
                        mother_field = self.driver.find_element(By.XPATH, selector)
                        logger.info(f"Found mother name field with selector: {selector}")
                        break
                    except NoSuchElementException:
                        continue
                
                if not mother_field:
                    logger.error("Could not find mother's name field with any selector")
                    raise NoSuchElementException("Mother's name field not found")
                
                mother_field.clear()
                mother_field.send_keys(MOTHER_NAME)
                time.sleep(0.5)
                
                # Find captcha image - try multiple selectors
                logger.info("Looking for captcha image...")
                captcha_img = None
                
                captcha_selectors = [
                    "//img[contains(@src, 'Captcha')]",
                    "//img[contains(@src, 'captcha')]",
                    "//img[contains(@alt, 'captcha')]",
                    "//img[contains(@alt, 'Captcha')]",
                    "//img[contains(@id, 'captcha')]",
                    "//img[contains(@id, 'Captcha')]",
                ]
                
                for selector in captcha_selectors:
                    try:
                        captcha_img = self.driver.find_element(By.XPATH, selector)
                        logger.info(f"[OK] Captcha image found with selector: {selector}")
                        break
                    except NoSuchElementException:
                        continue
                
                # if not captcha_img:
                #     logger.warning("No captcha image found - proceeding without captcha")
                #     captcha_solved = True  # Assume no captcha required
                # else:
                
                if not captcha_img:
                    logger.warning("No captcha image found - proceeding without captcha")
                    captcha_solved = True  # Assume no captcha required
                else:
                    # Solve the captcha
                    logger.info("Solving captcha using OCR...")
                    captcha_text = self.captcha_solver.solve_captcha(captcha_img)
                    
                    if not captcha_text:
                        logger.warning(f"Failed to solve captcha on attempt {attempt + 1}")
                        
                        # On last attempt, offer manual entry
                        if attempt == max_captcha_attempts - 1:
                            logger.info("\n" + "="*60)
                            logger.info("OCR FAILED - MANUAL CAPTCHA ENTRY REQUIRED")
                            logger.info("="*60)
                            logger.info("Look at the browser window and view the captcha")
                            logger.info("="*60)
                            
                            try:
                                # Give user 60 seconds to enter captcha manually
                                captcha_text = input("Enter the captcha manually (or press Enter to skip): ").strip()
                                if captcha_text:
                                    logger.info(f"Manual captcha entered: {captcha_text}")
                                else:
                                    logger.warning("No captcha entered, will skip this attempt")
                                    continue
                            except:
                                logger.warning("Could not get manual input")
                                continue
                        else:
                            # Don't click refresh - just close modal and retry from beginning
                            logger.info("Will close modal and retry from start...")
                            try:
                                close_btn = self.driver.find_element(By.XPATH, "//button[@class='close'] | //button[contains(@class, 'close')]")
                                close_btn.click()
                                time.sleep(1)
                            except:
                                pass
                            continue
                    
                    # Find captcha input field and enter the solved text
                    logger.info(f"Entering captcha text: {captcha_text}")
                    captcha_field = None
                    
                    captcha_field_selectors = [
                        "//input[@placeholder='Enter Captcha Text']",
                        "//input[contains(@placeholder, 'Captcha')]",
                        "//input[contains(@id, 'captcha') or contains(@id, 'Captcha')]",
                        "//input[contains(@name, 'captcha') or contains(@name, 'Captcha')]",
                        "(//input[@type='text'])[3]",  # Third text input as fallback
                    ]
                    
                    for selector in captcha_field_selectors:
                        try:
                            captcha_field = self.driver.find_element(By.XPATH, selector)
                            logger.info(f"Found captcha field with selector: {selector}")
                            break
                        except NoSuchElementException:
                            continue
                    
                    if not captcha_field:
                        logger.error("Could not find captcha input field")
                        continue
                    
                    captcha_field.clear()
                    captcha_field.send_keys(captcha_text)
                    captcha_solved = True
                time.sleep(0.5)
                
                # Find and click submit button - try multiple selectors
                logger.info("Looking for submit button...")
                submit_button = None
                
                submit_selectors = [
                    "//button[contains(text(), 'Check Result')]",
                    "//button[contains(text(), 'Submit')]",
                    "//input[@type='submit']",
                    "//button[@type='submit']",
                    "//input[@value='Check Result']",
                    "//input[@value='Submit']",
                ]
                
                for selector in submit_selectors:
                    try:
                        submit_button = self.driver.find_element(By.XPATH, selector)
                        logger.info(f"Found submit button with selector: {selector}")
                        break
                    except NoSuchElementException:
                        continue
                
                if not submit_button:
                    logger.error("Could not find submit button")
                    continue
                
                logger.info("Clicking submit button...")
                submit_button.click()
                
                # Wait for result to load
                logger.info("Waiting for result PDF to open...")
                time.sleep(5)
                
                # Check for error messages (invalid captcha, wrong credentials, etc.)
                try:
                    error_elements = self.driver.find_elements(
                        By.XPATH,
                        "//*[contains(text(), 'Invalid') or contains(text(), 'Wrong') or contains(text(), 'Incorrect') or contains(text(), 'not found')]"
                    )
                    
                    for error_elem in error_elements:
                        if error_elem.is_displayed():
                            error_text = error_elem.text
                            logger.warning(f"Error message detected: {error_text}")
                            
                            if 'captcha' in error_text.lower():
                                logger.info("Captcha was incorrect, retrying...")
                                # Close modal and retry
                                try:
                                    close_btn = self.driver.find_element(By.XPATH, "//button[@class='close']")
                                    close_btn.click()
                                    time.sleep(1)
                                except:
                                    pass
                                continue
                            else:
                                logger.error(f"Form error: {error_text}")
                                return False
                                
                except NoSuchElementException:
                    pass  # No error, continue
                
                # Check if PDF opened in new tab
                if len(self.driver.window_handles) > 1:
                    logger.info("[OK] PDF opened in new tab!")
                    
                    # Switch to new tab
                    self.driver.switch_to.window(self.driver.window_handles[-1])
                    time.sleep(2)
                    
                    # Get PDF URL
                    pdf_url = self.driver.current_url
                    logger.info(f"PDF URL: {pdf_url}")
                    
                    # PDF should auto-download or can be manually saved
                    # Wait a bit for download
                    time.sleep(5)
                    
                    logger.info("[OK] Result PDF should be downloading/downloaded!")
                    self.result_found = True
                    return True
                
                # Check if result is displayed on same page
                try:
                    # Look for result content or download button
                    result_indicator = self.driver.find_element(
                        By.XPATH,
                        "//*[contains(text(), 'Result') or contains(text(), 'Mark') or contains(text(), 'Grade')]"
                    )
                    logger.info("[OK] Result page loaded!")
                    
                    # Try to find and click download/print button
                    try:
                        download_btn = self.driver.find_element(
                            By.XPATH,
                            "//button[contains(text(), 'Download') or contains(text(), 'Print') or contains(text(), 'PDF')]"
                        )
                        download_btn.click()
                        logger.info("Clicked download button")
                        time.sleep(5)
                    except NoSuchElementException:
                        logger.info("No download button found - result might be displayed inline")
                        # Take screenshot of result
                        screenshot_path = DOWNLOAD_DIR / f"result_screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                        self.driver.save_screenshot(str(screenshot_path))
                        logger.info(f"Result screenshot saved: {screenshot_path}")
                    
                    self.result_found = True
                    return True
                    
                except NoSuchElementException:
                    logger.warning("Could not confirm if result loaded successfully")
                    
                    # Wait a bit more
                    time.sleep(5)
                    
                    # If we made it here without errors, assume success
                    logger.info("[OK] Form submitted successfully")
                    self.result_found = True
                    return True
                    
            except Exception as e:
                logger.error(f"Error in attempt {attempt + 1}: {e}")
                import traceback
                logger.error(traceback.format_exc())
                
                # Close the modal before retrying
                try:
                    logger.info("Attempting to close modal...")
                    # Try multiple methods to close the modal
                    close_selectors = [
                        "//button[@class='close']",
                        "//button[contains(@class, 'close')]",
                        "//span[@class='close']",
                        "//a[@class='close']",
                        "//button[@data-dismiss='modal']",
                    ]
                    for selector in close_selectors:
                        try:
                            close_btn = self.driver.find_element(By.XPATH, selector)
                            close_btn.click()
                            logger.info("Modal closed successfully")
                            time.sleep(1)
                            break
                        except:
                            continue
                except Exception as close_error:
                    logger.warning(f"Could not close modal: {close_error}")
                
                if attempt < max_captcha_attempts - 1:
                    logger.info("Retrying...")
                    try:
                        # Try to go back to dashboard
                        self.driver.get(WEBSITE_URL)
                        time.sleep(2)
                        # Find the button again
                        result_button = self.check_result_available()
                        if not result_button:
                            logger.error("Could not find result button again")
                            return False
                    except:
                        pass
                continue
        
        logger.error("Failed after all attempts")
        return False
    
    def show_notification(self):
        """Show desktop notification (cross-platform)"""
        try:
            import platform
            system = platform.system()
            
            message = f"Your result for {TARGET_EXAM} has been downloaded!"
            
            if system == "Windows":
                try:
                    from win10toast import ToastNotifier
                    toaster = ToastNotifier()
                    toaster.show_toast(
                        "Exam Result Available!",
                        message,
                        duration=10,
                        icon_path=None
                    )
                except ImportError:
                    logger.info("Install win10toast for notifications: pip install win10toast")
                    
            elif system == "Darwin":  # macOS
                os.system(f'osascript -e \'display notification "{message}" with title "🎉 Result Available!"\'')
                
            elif system == "Linux":
                os.system(f'notify-send "🎉 Exam Result Available!" "{message}"')
                
        except Exception as e:
            logger.warning(f"Could not show notification: {e}")
    
    def run(self):
        """Main monitoring loop"""
        logger.info("=" * 80)
        logger.info("AUTOMATED EXAM RESULT FETCHER WITH OCR CAPTCHA SOLVER")
        logger.info("=" * 80)
        logger.info(f"Target Exam: {TARGET_EXAM}")
        logger.info(f"Seat Number: {SEAT_NUMBER}")
        logger.info(f"Mother Name: {MOTHER_NAME}")
        logger.info(f"Check Interval: {CHECK_INTERVAL} seconds ({CHECK_INTERVAL // 60} minutes)")
        logger.info(f"Download Directory: {DOWNLOAD_DIR}")
        logger.info(f"Captcha Images: {self.captcha_solver.captcha_dir}")
        logger.info(f"Log File: {log_file}")
        logger.info("=" * 80)
        
        if not self.setup_driver():
            logger.error("Failed to initialize browser. Exiting.")
            return
        
        check_count = 0
        
        try:
            while not self.result_found:
                check_count += 1
                logger.info(f"\n{'='*80}")
                logger.info(f"CHECK #{check_count} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                logger.info(f"{'='*80}")
                
                result_button = self.check_result_available()
                
                if result_button:
                    logger.info("*** RESULT IS AVAILABLE! Starting download process...")
                    
                    if self.fill_form_and_download(result_button):
                        logger.info("\n" + "=" * 80)
                        logger.info("*** SUCCESS! RESULT HAS BEEN DOWNLOADED!")
                        logger.info("=" * 80)
                        logger.info(f"[FILE] Download Location: {DOWNLOAD_DIR}")
                        logger.info(f"[IMG] Captcha Images: {self.captcha_solver.captcha_dir}")
                        logger.info(f"[LOG] Log File: {log_file}")
                        logger.info("=" * 80)
                        
                        self.show_notification()
                        break
                    else:
                        logger.error("Failed to download result. Will retry in next cycle.")
                else:
                    logger.info(f"[WAIT] Result not available yet.")
                    logger.info(f"[TIME] Next check in {CHECK_INTERVAL // 60} minutes at {datetime.fromtimestamp(time.time() + CHECK_INTERVAL).strftime('%H:%M:%S')}")
                
                # Wait before next check (unless result found)
                if not self.result_found:
                    time.sleep(CHECK_INTERVAL)
                    
        except KeyboardInterrupt:
            logger.info("\n\n[STOP] Stopped by user (Ctrl+C)")
        except Exception as e:
            logger.error(f"[ERROR] Unexpected error: {e}")
            import traceback
            logger.error(traceback.format_exc())
        finally:
            if self.driver:
                logger.info("Closing browser...")
                self.driver.quit()
                logger.info("Browser closed.")


if __name__ == "__main__":
    print("\n" + "=" * 80)
    print("  AUTOMATED EXAM RESULT FETCHER WITH OCR CAPTCHA SOLVER")
    print("  University of Pune Result Portal")
    print("=" * 80)
    print(f"  Target: {TARGET_EXAM}")
    print(f"  Seat No: {SEAT_NUMBER}")
    print(f"  Results: {DOWNLOAD_DIR}")
    print(f"  Logs: {log_file}")
    print("\n  Press Ctrl+C to stop")
    print("=" * 80 + "\n")
    
    fetcher = ResultFetcher()
    fetcher.run()