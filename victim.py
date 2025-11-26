#!/usr/bin/env python3
"""
Victim server - Simple TCP server listening on port 8080
This represents the target of the DDoS attack
"""

import socket
import sys

def run_victim_server(port=8080):
    """Run a simple TCP server"""
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        server_socket.bind(('0.0.0.0', port))
        server_socket.listen(5)
        print(f"[VICTIM] Server listening on port {port}")
        print(f"[VICTIM] Waiting for connections...")
        
        connection_count = 0
        
        while True:
            try:
                client_socket, addr = server_socket.accept()
                connection_count += 1
                print(f"[VICTIM] ✓ Connection #{connection_count} from {addr[0]}:{addr[1]}")
                
                # Send welcome message
                message = f"Welcome! Connection #{connection_count} successful.\n"
                client_socket.send(message.encode('utf-8'))
                client_socket.close()
                
            except KeyboardInterrupt:
                print("\n[VICTIM] Server shutting down...")
                break
            except Exception as e:
                print(f"[VICTIM] Error: {e}")
                
    except OSError as e:
        print(f"[VICTIM] Failed to start server: {e}")
        sys.exit(1)
    finally:
        server_socket.close()

if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    run_victim_server(port)

