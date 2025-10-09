#!/usr/bin/env python3
"""Run Terra webhook receiver with ngrok for testing."""

import subprocess
import sys
import time
import requests
import json

def check_ngrok_installed():
    """Check if ngrok is installed."""
    try:
        subprocess.run(['ngrok', 'version'], capture_output=True, check=True)
        return True
    except:
        return False

def main():
    print("🌐 Terra Webhook Setup")
    print("=" * 60)
    
    # Check ngrok
    if not check_ngrok_installed():
        print("\n❌ ngrok not found. Please install it:")
        print("   brew install ngrok")
        print("   or download from: https://ngrok.com/download")
        return
    
    print("\n📋 Instructions:")
    print("1. I'll start the webhook server on port 8080")
    print("2. I'll create an ngrok tunnel to expose it publicly")
    print("3. Copy the ngrok URL and use it in Terra's webhook configuration")
    print("4. Terra will send real-time data to this endpoint")
    
    input("\nPress Enter to continue...")
    
    # Start webhook server
    print("\n🚀 Starting webhook server...")
    webhook_process = subprocess.Popen([
        sys.executable, 
        "src/adapters/terra_webhook.py"
    ])
    
    time.sleep(2)  # Give server time to start
    
    # Start ngrok
    print("\n🌐 Starting ngrok tunnel...")
    ngrok_process = subprocess.Popen([
        'ngrok', 'http', '8080'
    ])
    
    time.sleep(3)  # Give ngrok time to start
    
    # Get ngrok URL
    try:
        response = requests.get('http://localhost:4040/api/tunnels')
        tunnels = response.json()
        
        if tunnels['tunnels']:
            public_url = tunnels['tunnels'][0]['public_url']
            webhook_url = f"{public_url}/terra/webhook"
            
            print("\n✅ Webhook server is running!")
            print("\n🔗 Your Terra Webhook URL:")
            print(f"   {webhook_url}")
            print("\n📝 In Terra Dashboard:")
            print("   1. Select 'Webhook' as destination")
            print("   2. Enter this URL in the webhook field")
            print("   3. Save the configuration")
            print("\n⏳ Waiting for webhook data (press Ctrl+C to stop)...")
            
            # Keep running
            webhook_process.wait()
            
    except KeyboardInterrupt:
        print("\n\n✋ Shutting down...")
        webhook_process.terminate()
        ngrok_process.terminate()
        print("✅ Webhook server stopped")
    except Exception as e:
        print(f"\n❌ Error getting ngrok URL: {e}")
        print("   Check http://localhost:4040 in your browser")

if __name__ == "__main__":
    main()