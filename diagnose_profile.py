"""
Profile Diagnostic Tool - Check if Chrome profile is being used correctly

This script helps diagnose profile loading issues by:
1. Starting Chrome with your profile
2. Navigating to Facebook
3. Checking if you're logged in
4. Displaying cookies and session information
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.scraper.browser_manager import BrowserManager
import time

def diagnose_profile(profile_path: str):
    """
    Diagnose profile loading and Facebook login status.
    
    Args:
        profile_path: Path to Chrome profile directory
    """
    print("="*70)
    print("PROFILE DIAGNOSTIC TOOL")
    print("="*70)
    
    profile_path_obj = Path(profile_path).resolve()
    
    if not profile_path_obj.exists():
        print(f"\n[X] ERROR: Profile path does not exist: {profile_path_obj}")
        print("   Run setup first:")
        print(f"   python main.py --setup-profile --profile {profile_path}")
        return
    
    print(f"\n[OK] Profile path exists: {profile_path_obj}")
    
    # Check what's in the profile
    default_profile = profile_path_obj / "Default"
    if default_profile.exists():
        print(f"[OK] Default profile directory found")
        
        # Check for important files
        cookies_file = default_profile / "Cookies"
        if cookies_file.exists():
            size = cookies_file.stat().st_size
            print(f"[OK] Cookies file found ({size:,} bytes)")
        else:
            print(f"[!] WARNING: No cookies file found")
    else:
        print(f"[!] WARNING: No Default profile directory")
    
    print("\n" + "="*70)
    print("STARTING BROWSER WITH PROFILE")
    print("="*70)
    
    try:
        # Start browser with profile
        print("\n[*] Initializing browser...")
        browser_manager = BrowserManager(
            browser_type='chrome',
            headless=False,  # Always visible for diagnostics
            profile_path=str(profile_path_obj)
        )
        
        print("[*] Starting browser...")
        driver = browser_manager.start()
        print("[OK] Browser started\n")
        
        # Navigate to Facebook
        print("="*70)
        print("CHECKING FACEBOOK LOGIN STATUS")
        print("="*70)
        
        print("\n[*] Navigating to Facebook...")
        driver.get("https://web.facebook.com/")
        time.sleep(3)
        
        current_url = driver.current_url
        print(f"[*] Current URL: {current_url}")
        
        # Check login status
        if "login" in current_url.lower():
            print("\n[X] NOT LOGGED IN - You're on the login page")
            print("   This means the profile didn't preserve your Facebook session")
            print("\n   Possible reasons:")
            print("   1. Facebook logged you out (security/timeout)")
            print("   2. Profile wasn't saved correctly during setup")
            print("   3. Chrome is using a different profile than expected")
            print("\n   Solution: Run setup again:")
            print(f"   python main.py --setup-profile --profile {profile_path}")
        else:
            print("\n[OK] APPEARS LOGGED IN - Not on login page")
            
            # Try to find user-specific elements
            try:
                # Check for common logged-in indicators
                page_source = driver.page_source.lower()
                
                indicators = [
                    ('logout', 'Logout option'),
                    ('profile', 'Profile link'),
                    ('notifications', 'Notifications'),
                    ('messages', 'Messages')
                ]
                
                found_indicators = []
                for keyword, description in indicators:
                    if keyword in page_source:
                        found_indicators.append(description)
                
                if found_indicators:
                    print(f"[OK] Found {len(found_indicators)} logged-in indicators:")
                    for indicator in found_indicators:
                        print(f"     - {indicator}")
                else:
                    print("[!] WARNING: No clear logged-in indicators found")
                    
            except Exception as e:
                print(f"[!] Could not verify login indicators: {e}")
        
        # Check cookies
        print("\n" + "="*70)
        print("COOKIE ANALYSIS")
        print("="*70)
        
        try:
            cookies = driver.get_cookies()
            print(f"\n[*] Total cookies: {len(cookies)}")
            
            # Count Facebook-specific cookies
            fb_cookies = [c for c in cookies if 'facebook' in c.get('domain', '').lower()]
            print(f"[*] Facebook cookies: {len(fb_cookies)}")
            
            if fb_cookies:
                print("\n[*] Sample Facebook cookies:")
                for cookie in fb_cookies[:5]:  # Show first 5
                    name = cookie.get('name', 'unknown')
                    domain = cookie.get('domain', 'unknown')
                    print(f"     - {name} (domain: {domain})")
            
            # Check for critical login cookies
            critical_cookies = ['c_user', 'xs', 'datr']
            found_critical = [c['name'] for c in cookies if c['name'] in critical_cookies]
            
            if found_critical:
                print(f"\n[OK] Found critical login cookies: {', '.join(found_critical)}")
                print("     This indicates you ARE logged in!")
            else:
                print(f"\n[!] WARNING: Missing critical login cookies")
                print("     This indicates you may NOT be logged in")
                
        except Exception as e:
            print(f"\n[X] Cookie analysis failed: {e}")
        
        # Check navigator.webdriver
        print("\n" + "="*70)
        print("ANTI-DETECTION VERIFICATION")
        print("="*70)
        
        try:
            webdriver_value = driver.execute_script("return navigator.webdriver")
            if webdriver_value is None or webdriver_value == "undefined":
                print("\n[OK] navigator.webdriver = undefined (stealth working!)")
            else:
                print(f"\n[!] WARNING: navigator.webdriver = {webdriver_value}")
                print("     This indicates automation is detectable")
        except Exception as e:
            print(f"\n[!] Could not check navigator.webdriver: {e}")
        
        # User agent
        try:
            user_agent = driver.execute_script("return navigator.userAgent")
            print(f"\n[*] User Agent: {user_agent[:80]}...")
        except Exception:
            pass
        
        print("\n" + "="*70)
        print("DIAGNOSTIC COMPLETE")
        print("="*70)
        print("\nBrowser will stay open for 30 seconds for manual inspection...")
        print("Press Ctrl+C to close immediately.\n")
        
        time.sleep(30)
        
        # Close browser
        print("\n[*] Closing browser...")
        browser_manager.stop()
        print("[OK] Browser closed")
        
    except KeyboardInterrupt:
        print("\n\n[!] Interrupted by user")
        try:
            browser_manager.stop()
        except:
            pass
    except Exception as e:
        print(f"\n[X] ERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Diagnose Chrome profile loading and Facebook login status'
    )
    parser.add_argument(
        '--profile',
        type=str,
        required=True,
        help='Path to Chrome profile directory'
    )
    
    args = parser.parse_args()
    diagnose_profile(args.profile)
