const fs = require('fs');
const path = require('path');
fs.copyFileSync(require.resolve('gsap/dist/gsap.min.js'), path.join(__dirname, '../web/gsap.min.js'));
