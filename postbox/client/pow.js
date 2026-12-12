// Browser side of the proof of work (for the Viewer to copy into web/js). No library, no third party.
// Usage: const pow = await solvePow(await (await fetch(URL + "/pow")).json());  then send {pow} with the letter.
export async function solvePow(ch, onTick) {
  const enc = new TextEncoder();
  for (let n = 0; n <= ch.maxnumber; n++) {
    const d = await crypto.subtle.digest("SHA-256", enc.encode(ch.salt + n));
    const h = Array.from(new Uint8Array(d), (b) => b.toString(16).padStart(2, "0")).join("");
    if (h === ch.challenge) return { challenge: ch.challenge, salt: ch.salt, signature: ch.signature, number: n };
    if (onTick && n % 5000 === 0) onTick(n / ch.maxnumber);
  }
  throw new Error("no solution");
}
