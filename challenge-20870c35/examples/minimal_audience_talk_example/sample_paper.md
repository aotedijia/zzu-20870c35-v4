# Synthetic Demo Paper: Adaptive Thermal-Aware Scheduling for Edge Spectroscopy Nodes

## Abstract
We present a synthetic benchmark study evaluating Adaptive Thermal-Aware Scheduling (ATAS) on low-power edge spectroscopy nodes. Across 4 synthetic chamber workloads (n = 30 runs each), ATAS reduces peak junction temperature by 11.4 C (from 74.2 C to 62.8 C) while maintaining 98.6% acquisition throughput and lifting mean SNR from 26.4 dB to 31.7 dB.

## 1. Motivation
Field-deployed portable Raman spectrometers rely on passive cooling. Sustained excitation drives junction temperatures above 70 C; fixed-duty throttling drops throughput to 84.1% and mean SNR to 26.4 dB.

## 2. Method
ATAS combines a lightweight 2-state RC thermal observer with event-triggered integration windows targeting a 62.8 C envelope with negligible MCU overhead (< 1.2% CPU).

## 3. Experimental Results (Synthetic Benchmark)
Table 1 summarizes synthetic chamber evaluation (n = 30 runs per profile):
- Fixed-Duty Baseline: Peak Temp 74.2 C, Throughput 84.1%, Mean SNR 26.4 dB (SD 0.8)
- Reactive Cutoff: Peak Temp 66.8 C, Throughput 91.2%, Mean SNR 28.9 dB (SD 0.6)
- ATAS (Ours): Peak Temp 62.8 C, Throughput 98.6%, Mean SNR 31.7 dB (SD 0.5)

## 4. Limitations & Scope
Current validation relies on synthetic thermal-chamber emulation; multi-day outdoor battery aging trials remain future hardware work.
