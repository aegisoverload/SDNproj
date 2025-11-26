#!/usr/bin/env python3
"""
Normal client - Tests legitimate TCP connections to the victim server
This should succeed even after an attack (as long as client is not the attacker)
"""

import socket
import sys
import time

def test_connection(server_ip, server_port=8080, num_attempts=3):
    """
    Test TCP connection to server
    
    Args:
        server_ip: IP address of the server
        server_port: Server port (default 8080)
        num_attempts: Number of connection attempts
    """
    print(f"[CLIENT] Testing connection to {server_ip}:{server_port}")
    print(f"[CLIENT] Number of attempts: {num_attempts}\n")
    
    success_count = 0
    fail_count = 0
    
    for i in range(num_attempts):
        print(f"[CLIENT] Attempt {i+1}/{num_attempts}...", end=' ')
        
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            
            start_time = time.time()
            sock.connect((server_ip, server_port))
            elapsed = time.time() - start_time
            
            response = sock.recv(1024).decode('utf-8')
            print(f"✓ Success! ({elapsed:.3f}s)")
            print(f"           Response: {response.strip()}")
            
            sock.close()
            success_count += 1
            
        except socket.timeout:
            print(f"✗ Timeout")
            fail_count += 1
        except ConnectionRefusedError:
            print(f"✗ Connection refused (server may not be running)")
            fail_count += 1
        except Exception as e:
            print(f"✗ Error: {e}")
            fail_count += 1
        
        # Small delay between attempts
        if i < num_attempts - 1:
            time.sleep(0.5)
    
    print(f"\n[CLIENT] Results: {success_count} successful, {fail_count} failed")
    
    if success_count == num_attempts:
        print(f"[CLIENT] ✓ All connections successful - not blacklisted!")
        return True
    elif success_count == 0:
        print(f"[CLIENT] ✗ All connections failed - may be blacklisted!")
        return False
    else:
        print(f"[CLIENT] ⚠ Partial success - check network conditions")
        return False

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python3 client.py <server_ip> [server_port] [num_attempts]")
        print("Example: python3 client.py 10.0.0.2 8080 3")
        sys.exit(1)
    
    server_ip = sys.argv[1]
    server_port = int(sys.argv[2]) if len(sys.argv) > 2 else 8080
    num_attempts = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    
    test_connection(server_ip, server_port, num_attempts)

