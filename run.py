"""Run the app from a source checkout: python run.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from yogaai.main import main

if __name__ == "__main__":
    main()
