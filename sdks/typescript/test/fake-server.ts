import { createServer, type IncomingHttpHeaders, type IncomingMessage, type ServerResponse } from "node:http";

/** A request the fake server received. */
export interface ReceivedRequest {
  method: string;
  url: string;
  headers: IncomingHttpHeaders;
  body: string;
  receivedAt: number;
}

/** Answers one request; called with the request number from 0. */
export type FakeHandler = (request: ReceivedRequest, response: ServerResponse, index: number) => void;

/** A local HTTP server that answers with scripted handlers and records what it receives. */
export interface FakeServer {
  url: string;
  requests: ReceivedRequest[];
  close(): Promise<void>;
}

async function readBody(message: IncomingMessage): Promise<string> {
  const chunks: Buffer[] = [];
  for await (const chunk of message) {
    chunks.push(Buffer.isBuffer(chunk) ? chunk : Buffer.from(String(chunk)));
  }
  return Buffer.concat(chunks).toString("utf8");
}

/** Starts a server; request n is answered by `handlers[n]`, or the last handler once they run out. */
export async function startFakeServer(...handlers: FakeHandler[]): Promise<FakeServer> {
  const requests: ReceivedRequest[] = [];
  const server = createServer((message, response) => {
    const receivedAt = Date.now();
    void readBody(message).then((body) => {
      const request: ReceivedRequest = {
        method: message.method ?? "",
        url: message.url ?? "",
        headers: message.headers,
        body,
        receivedAt,
      };
      const index = requests.length;
      requests.push(request);
      const handler = handlers[Math.min(index, handlers.length - 1)];
      handler?.(request, response, index);
    });
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  const address = server.address();
  if (typeof address !== "object" || address === null) {
    throw new Error("The fake server has no TCP address");
  }
  return {
    url: `http://127.0.0.1:${address.port}`,
    requests,
    close: () =>
      new Promise((resolve) => {
        server.closeAllConnections();
        server.close(() => resolve());
      }),
  };
}

/** Answers with a problem document. */
export function problem(
  status: number,
  code: string,
  extra: { detail?: string; headers?: Record<string, string> } = {},
): FakeHandler {
  return (_request, response) => {
    response.writeHead(status, { "content-type": "application/problem+json", ...extra.headers });
    response.end(
      JSON.stringify({
        type: `https://pressjet.dev/errors/${code}`,
        title: `Title of ${code}`,
        status,
        code,
        detail: extra.detail,
        requestId: "req-from-body",
      }),
    );
  };
}

/** Answers 200 with bytes or JSON. */
export function ok(body: string | Uint8Array | object, contentType = "application/pdf"): FakeHandler {
  return (_request, response) => {
    if (typeof body === "string" || body instanceof Uint8Array) {
      response.writeHead(200, { "content-type": contentType });
      response.end(body);
      return;
    }
    response.writeHead(200, { "content-type": "application/json" });
    response.end(JSON.stringify(body));
  };
}
