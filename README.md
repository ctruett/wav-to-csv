# .wav to .csv
Simple converting .wav file to .csv file with python.
Inspired by [HadrienG2] https://github.com/HadrienG2/wav-csv-conversion

This Project provide converting process wav file to csv file for data analysis or processing.


# wav2csv How use
0. Need scipy and pandas [pip install scipy],[pip install pandas] and python over 3.6
1. Put `.wav` files in the `input` directory.
2. After it finish load it begin to split channels and save to the `output` directory. (If the audio type is mono it returns `output/sample.csv`. If stereo it returns `output/sample_L.csv` and `output/sample_R.csv`.)
3. Done!

Smoothing can be selected when running the script:

```sh
python wav2csv.py --smoothing 1/3
```

Available smoothing options are `1`, any `1/N` value from `1/2` through `1/16`, and `none`.
If no option is provided, the script uses `1/3` octave smoothing.

# And...
sample wav file comes from BBC fx sound - http://bbcsfx.acropolis.org.uk/
Any commits are welcomed
