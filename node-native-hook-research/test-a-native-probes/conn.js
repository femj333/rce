// conn.js
const net = require('net');
const N = 3000;
let accepted = 0, connects = 0;
const server = net.createServer(s => { accepted++; s.end(); })
  .listen(0, '127.0.0.1', () => {
    const port = server.address().port;
    (function next() {
        if (connects === N) {
            server.close();
            console.log('connects', connects, 'accepted', accepted);
            return;
        }
        connects++;
        net.connect({ port, host:'127.0.0.1' })
            .on('error', () => {})
            .once('close', next);
    })();
});