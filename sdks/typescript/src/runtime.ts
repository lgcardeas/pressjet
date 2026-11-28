/**
 * Facts about the JavaScript runtime, read without assuming Node.
 *
 * @module
 */

/** Reads an environment variable where an environment exists; `undefined` elsewhere. */
export function readEnvironment(name: string): string | undefined {
  try {
    const processValue: unknown = Reflect.get(globalThis, "process");
    if (typeof processValue !== "object" || processValue === null) {
      return undefined;
    }
    const environment: unknown = Reflect.get(processValue, "env");
    if (typeof environment !== "object" || environment === null) {
      return undefined;
    }
    const value: unknown = Reflect.get(environment, name);
    return typeof value === "string" && value !== "" ? value : undefined;
  } catch {
    // Deno without --allow-env throws on access.
    return undefined;
  }
}

/** Whether the code runs in a browser page or worker, which forbid setting `User-Agent`. */
export function isBrowser(): boolean {
  return (
    typeof Reflect.get(globalThis, "document") === "object" ||
    typeof Reflect.get(globalThis, "importScripts") === "function"
  );
}

/** A new random request id: a UUID where the runtime offers one, else 32 random hex digits. */
export function newRequestId(): string {
  const cryptoValue: unknown = Reflect.get(globalThis, "crypto");
  if (typeof cryptoValue === "object" && cryptoValue !== null) {
    const randomUUID: unknown = Reflect.get(cryptoValue, "randomUUID");
    if (typeof randomUUID === "function") {
      const id: unknown = randomUUID.call(cryptoValue);
      if (typeof id === "string") {
        return id;
      }
    }
  }
  let id = "";
  for (let index = 0; index < 32; index += 1) {
    id += Math.floor(Math.random() * 16).toString(16);
  }
  return id;
}
