"""Optional external scheduler entry point."""
import os, sys
from datetime import date

if __name__ == '__main__':
    if sys.argv[1:] not in (['demo'], ['csv']):
        sys.exit('Usage: python morning.py demo|csv')
    os.environ['PULSE_MODE'] = sys.argv[1]
    from app import run
    run(date.today())
