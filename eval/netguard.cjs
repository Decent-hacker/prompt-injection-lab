// Refuse any non-loopback connection made by Node during an evaluation.
const net = require("node:net");
const dns = require("node:dns");
const ok = (h) => !h || ["127.0.0.1", "::1", "localhost"].includes(h);
const connect = net.Socket.prototype.connect;
net.Socket.prototype.connect = function (...args) {
  const first = Array.isArray(args[0]) ? args[0][0] : args[0];
  const host = first && typeof first === "object" ? first.host : args[1];
  const isPath = (first && typeof first === "object" && first.path) || typeof first === "string";
  if (!isPath && typeof host === "string" && !ok(host)) {
    process.nextTick(() => this.destroy(new Error("outbound access is off during evaluation")));
    return this;
  }
  return connect.apply(this, args);
};
const lookup = dns.lookup;
dns.lookup = function (host, ...rest) {
  if (!ok(host)) {
    const done = rest[rest.length - 1];
    return process.nextTick(() => done(new Error("outbound access is off during evaluation")));
  }
  return lookup.call(dns, host, ...rest);
};
