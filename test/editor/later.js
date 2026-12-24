const fs = require('fs');
const source = fs.readFileSync(process.argv[2], 'utf8');
const start = source.indexOf('const materialIconRegex');
const body = source.slice(start, source.indexOf('/***/ }', start));
const clean = new Function('utils_1', body + '\nreturn cleanDartdoc;')({ escapeRegExp: t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') });
const texts = JSON.parse(fs.readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(texts.map(t => clean(t, 'file:///$1.png'))));
