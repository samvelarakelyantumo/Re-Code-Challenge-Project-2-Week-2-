# Re-Code-Challenge-Project-2-Week-2-
Team Leader:Samvel Arakelyan         Project Made by:Manuk Ohanyan &amp; Hasmik Poghosyan
# Project 2

The program starts with no data. `data.json`, `schedule_config.json`,
`plan.json`, `plan.csv` and `history.json` are created automatically when you
add units, change settings, or run `schedule`.

## Test Info

```
pip install pytest
python -m pytest
```

## Add the units

IDs are assigned automatically (1, 2, 3 ...).

```
python main.py add "test1" 10
python main.py add "test2" 5
python main.py add "test3" 8
python main.py list
```

## Add dependencies

`link X Y` means "unit X needs unit Y to finish first".

```
python main.py link 3 1      # test3 needs test1
python main.py link 3 2      # test3 needs test2
```

## Earliest starts, schedule, timeline

```
python main.py earliest      # earliest possible times, ignoring the limit
python main.py schedule      # phases, table, totals and the text timeline
```

`schedule` also saves `plan.json` + `plan.csv` and stores the run in
`history.json`. To only look at it without saving:

```
python main.py schedule --no-save
```

## Change the limit and tie-break

```
python main.py config                                  # show settings
python main.py config set max_parallel 1
python main.py schedule
python main.py config set max_parallel 2
python main.py config set tie_break longest_first
python main.py schedule
python main.py config set max_parallel none            # no limit
```

Tie-break values: `id`, `label`, `longest_first`, `shortest_first`,
`critical_path`.

Try a setting for one run only (not saved to the config file):

```
python main.py schedule --limit 1 --tie-break critical_path --no-save
```

## Edit, regenerate, compare

`update` changes a unit, then rebuilds, shows and saves the full plan.

```
python main.py update 1 --weight 20          # new duration
python main.py update 3 --deps 1             # new FULL dependency list
python main.py update 3 --deps               # clear dependencies
python main.py unlink 3 1                    # remove one dependency
python main.py history                       # all stored runs
python main.py compare                       # last two runs
python main.py compare 1 2                   # any two runs
```

## Validation errors

Each of these is rejected and nothing is changed (assuming the units above):

```
python main.py update 1 --weight -5          # weight must be positive
python main.py update 1 --deps 3             # circular dependency
python main.py update 1 --deps 99            # unknown ID
python main.py config set max_parallel 0     # limit must be >= 1 (or none)
```

## Interactive menu

Run `python main.py` with no command to use the menu instead.

## Use other files

```
python main.py --file other.json --config other_config.json schedule
```
