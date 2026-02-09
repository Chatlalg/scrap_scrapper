# Automated Exam Result Fetcher with OCR Captcha Solver

## ⚠️ Research Use Only
This script is designed for testing captcha security mechanisms for research purposes.

## Features
- ✅ Monitors University of Pune results website every 5 minutes
- ✅ Automatically detects when your exam result is published
- ✅ **Solves numeric captchas using OCR** (Optical Character Recognition)
- ✅ Fills in your credentials automatically
- ✅ Downloads result PDF
- ✅ Saves captcha images for analysis

## Prerequisites

### 1. Install Python
- Download Python 3.8 or higher from https://www.python.org/downloads/
- During installation, **check "Add Python to PATH"**

### 2. Install Google Chrome
- Download from https://www.google.com/chrome/

### 3. Install Tesseract-OCR
**This is required for captcha solving!**

#### Windows:
1. Download installer from: https://github.com/UB-Mannheim/tesseract/wiki
2. Run the installer (tesseract-ocr-w64-setup-v5.x.x.exe)
3. During installation, note the installation path (usually `C:\Program Files\Tesseract-OCR`)
4. Add to PATH or set in script:
   ```python
   pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
   ```

#### Mac:
```bash
brew install tesseract
```

#### Linux (Ubuntu/Debian):
```bash
sudo apt-get update
sudo apt-get install tesseract-ocr
sudo apt-get install libtesseract-dev
```

## Installation Steps

### 1. Install Python Packages

**Windows:**
```cmd
pip install -r requirements_ocr.txt
```

**Mac/Linux:**
```bash
pip3 install -r requirements_ocr.txt
```

### 2. Verify Tesseract Installation

**Test if Tesseract is installed:**
```bash
tesseract --version
```

You should see output like:
```
tesseract 5.x.x
```

## Running the Script

**Windows:**
```cmd
python result_fetcher_with_ocr.py
```

**Mac/Linux:**
```bash
python3 result_fetcher_with_ocr.py
```

## How OCR Captcha Solving Works

1. **Captcha Detection**: Script automatically finds the captcha image on the form
2. **Image Capture**: Takes a screenshot of the captcha
3. **Preprocessing**: 
   - Converts to grayscale
   - Applies thresholding
   - Removes noise
   - Resizes for better accuracy
4. **OCR Processing**: Uses Tesseract to extract digits
5. **Validation**: Filters out non-numeric characters
6. **Auto-Fill**: Enters the captcha text automatically
7. **Retry Logic**: If captcha fails, tries again (up to 3 attempts)

## Captcha Images Storage

All captcha images are saved for analysis:
- **Location**: `Downloads/ExamResults/captcha_images/`
- **Format**: 
  - `captcha_YYYYMMDD_HHMMSS.png` - Original screenshot
  - `captcha_YYYYMMDD_HHMMSS_processed.png` - Preprocessed image

This helps you:
- Review which captchas were solved correctly
- Analyze captcha patterns
- Improve OCR accuracy

## What to Expect

### During Execution:
```
--- Check #1 at 2026-02-09 14:30:00 ---
Checking website: https://onlineresults.unipune.ac.in/...
Found 8 rows in the results table
Target exam 'T.E.(2019 CREDIT PAT.) WINTER SESSION 2025' not found yet
Result not available yet. Next check in 5 minutes...
```

### When Result is Found:
```
🎉 RESULT IS AVAILABLE! Starting download process...
Clicking 'Go for Result' button
Filling in seat number
Filling in mother's name
Looking for captcha...
Captcha found, solving... (Attempt 1/3)
Captcha screenshot saved: .../captcha_20260209_143045.png
✓ Captcha solved: 12345
Captcha entered: 12345
Submitting form
Waiting for result PDF...
✓ Result download process completed!
```

## Download Locations

- **Result PDF**: `Downloads/ExamResults/`
- **Captcha Images**: `Downloads/ExamResults/captcha_images/`
- **Log File**: `Downloads/ExamResults/result_fetcher_YYYYMMDD.log`

## Troubleshooting

### "Tesseract not found" Error

**Windows:**
Add this line at the top of the script (after imports):
```python
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
```

**Mac/Linux:**
```bash
which tesseract  # Check installation path
```

### Captcha Not Solving Correctly

1. **Check captcha images** in `captcha_images/` folder
2. **Improve preprocessing**: The script already includes:
   - Grayscale conversion
   - Noise removal
   - Thresholding
   - Image resizing

3. **Manual testing**:
```python
from result_fetcher_with_ocr import CaptchaSolver
solver = CaptchaSolver()
result = solver.solve_captcha(captcha_image_path="path/to/captcha.png")
print(result)
```

### Low OCR Accuracy

Try adjusting preprocessing parameters in the script:
```python
# In preprocess_image method
_, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)  # Adjust threshold value
```

### Script Can't Find Captcha Field

The script looks for common captcha patterns. If it fails:
1. Check the HTML source of the form
2. Update the XPath in the script:
```python
captcha_img = self.driver.find_element(
    By.XPATH,
    "//img[@id='your-captcha-id']"  # Update this
)
```

## Configuration

Edit these in `result_fetcher_with_ocr.py`:

```python
TARGET_EXAM = "T.E.(2019 CREDIT PAT.) WINTER SESSION 2025"
SEAT_NUMBER = "S400050753"
MOTHER_NAME = "Masai"
CHECK_INTERVAL = 300  # 5 minutes
```

## Advanced: Improving OCR Accuracy

### Custom Tesseract Configuration

The script uses:
```python
custom_config = r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789'
```

Where:
- `--oem 3`: OCR Engine Mode (LSTM neural networks)
- `--psm 7`: Page Segmentation Mode (single line of text)
- `tessedit_char_whitelist=0123456789`: Only allow digits

### Try Different PSM Modes

If accuracy is low, try different PSM values:
- `--psm 6`: Uniform block of text
- `--psm 7`: Single line of text (default)
- `--psm 8`: Single word
- `--psm 13`: Raw line

### Additional Preprocessing

You can add more preprocessing steps:
```python
# Morphological operations
kernel = np.ones((2,2), np.uint8)
morph = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)

# Dilation
dilated = cv2.dilate(thresh, kernel, iterations=1)
```

## Testing the OCR Independently

Create a test script:
```python
from result_fetcher_with_ocr import CaptchaSolver
from PIL import Image

solver = CaptchaSolver()

# Test with a captcha image
result = solver.solve_captcha(captcha_image_path="test_captcha.png")
print(f"Solved: {result}")
```

## Performance Metrics

The script logs:
- ✅ Captcha solving success rate
- ✅ Processing time
- ✅ All captcha attempts (saved as images)

Review the log file to analyze performance:
```
Downloads/ExamResults/result_fetcher_YYYYMMDD.log
```

## Security & Privacy

- All processing happens locally on your computer
- Captcha images are saved locally only
- No data is sent to external servers (except the target website)
- Your credentials are only in the script on your machine

## Research Use Disclaimer

This tool is for:
- ✅ Testing captcha security mechanisms
- ✅ Academic research purposes
- ✅ Understanding OCR capabilities
- ✅ Personal result checking automation

Not for:
- ❌ Bypassing security measures maliciously
- ❌ Unauthorized access
- ❌ Commercial use without permission

## Tips for Success

1. **Test First**: Run manually once to see the captcha type
2. **Check Images**: Review saved captcha images to ensure quality
3. **Adjust Timing**: Give OCR processing time to work
4. **Monitor Logs**: Check logs for errors and success rates
5. **Stable Internet**: Ensure good connection
6. **Keep Chrome Updated**: Latest version works best

## Support

If issues persist:
1. Check `result_fetcher_YYYYMMDD.log`
2. Review captcha images in `captcha_images/`
3. Test Tesseract: `tesseract test.png output`
4. Verify all dependencies are installed

---

**Happy Testing! 🔍**
