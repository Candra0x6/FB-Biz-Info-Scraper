"""
Fix Chrome Profile Directory Permissions

This script helps fix common permission issues with Chrome profile directories on Windows.
"""

import sys
import os
from pathlib import Path
import subprocess

def fix_profile_permissions(profile_path: str):
    """
    Fix permissions for Chrome profile directory.
    
    Args:
        profile_path: Path to Chrome profile directory
    """
    print("="*70)
    print("CHROME PROFILE PERMISSION FIXER")
    print("="*70)
    
    profile_path_obj = Path(profile_path).resolve()
    
    print(f"\nProfile path: {profile_path_obj}")
    print(f"Profile path (forward slashes): {str(profile_path_obj).replace(chr(92), '/')}")
    
    # Create directory if it doesn't exist
    if not profile_path_obj.exists():
        print("\n[*] Creating profile directory...")
        try:
            profile_path_obj.mkdir(parents=True, exist_ok=True)
            print("[OK] Directory created successfully")
        except Exception as e:
            print(f"[X] Failed to create directory: {e}")
            return False
    else:
        print("\n[OK] Directory already exists")
    
    # Check if directory is writable
    print("\n[*] Checking directory permissions...")
    
    test_file = profile_path_obj / "test_write.tmp"
    try:
        # Try to create a test file
        test_file.write_text("test")
        test_file.unlink()
        print("[OK] Directory is writable")
    except Exception as e:
        print(f"[X] Directory is NOT writable: {e}")
        print("\n[*] Attempting to fix permissions...")
        
        # On Windows, try to take ownership
        try:
            # Grant full control to current user
            username = os.getenv('USERNAME')
            cmd = f'icacls "{profile_path_obj}" /grant {username}:F /T'
            print(f"[*] Running: {cmd}")
            
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            
            if result.returncode == 0:
                print("[OK] Permissions fixed successfully")
            else:
                print(f"[!] Permission fix may have failed: {result.stderr}")
                
        except Exception as e:
            print(f"[X] Could not fix permissions: {e}")
            return False
    
    # Check directory contents
    print("\n[*] Checking directory contents...")
    try:
        items = list(profile_path_obj.iterdir())
        if items:
            print(f"[OK] Found {len(items)} items in directory:")
            for item in items[:5]:  # Show first 5
                print(f"     - {item.name}")
        else:
            print("[*] Directory is empty (this is normal for new profiles)")
    except Exception as e:
        print(f"[X] Could not list directory: {e}")
    
    # Provide recommendations
    print("\n" + "="*70)
    print("RECOMMENDATIONS")
    print("="*70)
    
    print("\n1. Use absolute path instead of relative path:")
    print(f"   --profile {profile_path_obj}")
    
    print("\n2. Make sure no other Chrome instances are using this profile:")
    print("   Get-Process chrome -ErrorAction SilentlyContinue | Stop-Process -Force")
    
    print("\n3. Avoid spaces and special characters in path:")
    if ' ' in str(profile_path_obj):
        print("   [!] WARNING: Your path contains spaces!")
        no_space_path = Path("D:/chrome_profile")
        print(f"   Consider using: {no_space_path}")
    else:
        print("   [OK] Your path looks good")
    
    print("\n4. Try using a different directory:")
    print("   --profile D:/fb_scraper_profile")
    
    print("\n5. Make sure your antivirus isn't blocking Chrome:")
    print("   Add exclusion for Python and Chrome in your antivirus")
    
    print("\n" + "="*70)
    print("TEST COMMAND")
    print("="*70)
    
    print("\nTry running with this exact path:")
    print(f'python main.py --profile "{profile_path_obj}" --query "test" --max-results 3')
    
    return True


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Fix Chrome profile directory permissions'
    )
    parser.add_argument(
        '--profile',
        type=str,
        default='./chrome_profile',
        help='Path to Chrome profile directory'
    )
    
    args = parser.parse_args()
    
    success = fix_profile_permissions(args.profile)
    
    if success:
        print("\n[OK] Profile directory is ready to use!\n")
    else:
        print("\n[X] Could not fix all issues. Try using a different path.\n")
