#!/bin/bash
# Makefile for P4 DDoS Mitigation Project

P4C=p4c-bm2-ss
P4C_ARGS=--p4v 16

P4_SRC=ddos_mitigation.p4
P4_JSON=ddos_mitigation.json


all: compile

compile:
	@echo "Compiling P4 program..."
	$(P4C) $(P4C_ARGS) -o $(P4_JSON) $(P4_SRC)
	@echo "✓ Compilation successful!"

run: compile
	@echo "Starting Mininet topology..."
	@sudo python3 topology.py

clean:
	@echo "Cleaning build files..."
	@rm -f $(P4_JSON)
	@rm -f *.pcap
	@rm -f /tmp/p4s.*.log
	@sudo mn -c
	@echo "✓ Clean complete!"

test:
	@echo "==================================================="
	@echo "DDoS Mitigation Test Suite"
	@echo "==================================================="
	@echo ""
	@echo "Please run the following commands in separate terminals:"
	@echo ""
	@echo "Terminal 1 (Victim Server on h2):"
	@echo "  mininet> xterm h2"
	@echo "  h2# python3 victim.py"
	@echo ""
	@echo "Terminal 2 (Normal Client on h1):"
	@echo "  mininet> xterm h1"
	@echo "  h1# python3 client.py 10.0.0.2"
	@echo ""
	@echo "Terminal 3 (Attacker on h3):"
	@echo "  mininet> xterm h3"
	@echo "  h3# python3 attacker.py 10.0.0.2"
	@echo ""
	@echo "After attack, test again from h1:"
	@echo "  h1# python3 client.py 10.0.0.2"
	@echo ""
	@echo "Expected results:"
	@echo "  - h1 can still connect (not blacklisted)"
	@echo "  - h3 cannot connect (blacklisted after SYN flood)"
	@echo "==================================================="

help:
	@echo "Available targets:"
	@echo "  make compile  - Compile P4 program"
	@echo "  make run      - Compile and start Mininet topology"
	@echo "  make clean    - Remove build files"
	@echo "  make test     - Show testing instructions"
	@echo "  make help     - Show this help message"

.PHONY: all compile run clean test help

