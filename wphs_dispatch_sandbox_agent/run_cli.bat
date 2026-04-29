@echo off
cd /d %~dp0
pip install -r requirements.txt
python main.py --data data/sample_high_water.csv --config config/constraints.yaml --output outputs/high_water_demo
pause
