# website/tools

`check_export.py <export.json> [--data website/dist/data.json]`: checks a case record exported from the site's bench against the data it names (data hash, claim ids, every score). Exit 0 when all match. From the package root:

```
python3 website/tools/check_export.py qa/exports/trace-leakage-case-01-func.json --data website/dist/data.json
```

Expected: `export check PASS: case 0, metric func, 0 problems`.
