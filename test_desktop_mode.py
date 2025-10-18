"""
Quick test to verify Chrome opens web.facebook.com (not m.facebook.com)
"""

from src.scraper.browser_manager import BrowserManager
import time

def test_desktop_mode():
    """Test that browser opens desktop Facebook"""
    print("\n" + "="*60)
    print("Testing Desktop Mode for Facebook")
    print("="*60)
    
    browser = BrowserManager(
        browser_type="chrome",
        headless=False,
        profile_path="chrome_profile"
    )
    
    try:
        print("\n[*] Starting Chrome browser...")
        driver = browser.start()
        
        print("[*] Navigating to Facebook...")
        driver.get("https://web.facebook.com/")
        time.sleep(3)
        
        current_url = driver.current_url
        print(f"\n[*] Current URL: {current_url}")
        
        if 'web.facebook.com' in current_url:
            print("✅ SUCCESS: Desktop mode (web.facebook.com)")
        elif 'm.facebook.com' in current_url:
            print("❌ FAIL: Mobile mode detected (m.facebook.com)")
            print("[*] Attempting to force desktop mode...")
            
            driver.delete_all_cookies()
            driver.get("https://web.facebook.com/")
            time.sleep(3)
            
            current_url = driver.current_url
            print(f"[*] New URL: {current_url}")
            
            if 'web.facebook.com' in current_url:
                print("✅ Fixed: Now using desktop mode")
            else:
                print("❌ Still on mobile mode")
        else:
            print(f"⚠️  Unknown URL: {current_url}")
        
        print("\n[*] Browser will stay open for 10 seconds...")
        time.sleep(10)
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        print("\n[*] Closing browser...")
        browser.stop()
        print("="*60 + "\n")

if __name__ == "__main__":
    test_desktop_mode()
