import assert from "node:assert/strict";
import { test } from "node:test";
import { isPublicMediaUrl } from "./media-fetch.mjs";

// IPv6 forms that carry an IPv4 address must be judged by that IPv4 address,
// otherwise a NAT64 or 6to4 path reaches loopback, private ranges or the
// cloud metadata service.
test("rejects IPv6 addresses that embed a private or loopback IPv4", () => {
  for (const host of [
    "[64:ff9b::7f00:1]", // NAT64 well-known prefix -> 127.0.0.1
    "[64:ff9b::a9fe:a9fe]", // NAT64 -> 169.254.169.254 (metadata)
    "[64:ff9b:1::a00:1]", // local-use NAT64 prefix -> 10.0.0.1
    "[64:ff9b:1:7f00:1:0:5db8:d822]", // local-use NAT64, /48 layout -> 127.0.0.1 (tail looks public)
    "[2002:7f00:1::]", // 6to4 -> 127.0.0.1
    "[2002:c0a8:101::1]", // 6to4 -> 192.168.1.1
    "[::127.0.0.1]", // IPv4-compatible -> 127.0.0.1
    "[::ffff:10.0.0.1]", // IPv4-mapped -> 10.0.0.1
    "[::ffff:0:7f00:1]", // SIIT IPv4-translated -> 127.0.0.1
    "[2001:0:4136:e378:8000:63bf:3fff:fdd2]", // Teredo tunnel
  ]) {
    assert.equal(isPublicMediaUrl(`http://${host}/a.mp4`), false, host);
  }
});

test("rejects IPv6 addresses outside global unicast 2000::/3", () => {
  for (const host of ["[100::1]", "[4000::1]", "[e000::1]"]) {
    assert.equal(isPublicMediaUrl(`http://${host}/a.mp4`), false, host);
  }
});

test("keeps public IPv4 and IPv6 addresses allowed", () => {
  for (const host of ["93.184.216.34", "[2606:4700::1111]", "[64:ff9b::5db8:d822]", "example.com"]) {
    assert.equal(isPublicMediaUrl(`https://${host}/a.mp4`), true, host);
  }
});
