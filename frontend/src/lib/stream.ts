import { StreamEvent } from "@/types/stream";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://localhost:8000";

export async function streamRequest<T>(
  endpoint: string,
  payload: unknown,
  onEvent: (event: StreamEvent) => void,
  signal?: AbortSignal
): Promise<T> {
  const response = await fetch(`${API_URL}${endpoint}`, {
    method: "POST",

    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream",
    },

    credentials: "include",

    body: JSON.stringify(payload),

    signal,
  });

  if (!response.ok) {
    throw new Error(
      `Request failed with status ${response.status}`
    );
  }

  if (!response.body) {
    throw new Error("Streaming response is unavailable.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  let buffer = "";

  try {
    while (true) {
      const { value, done } = await reader.read();

      if (done) {
        buffer += decoder.decode();
      } else {
        buffer += decoder.decode(value, {
          stream: true,
        });
      }

      while (true) {
        const separator = /\r?\n\r?\n/.exec(buffer);

        if (!separator) break;

        const rawEvent = buffer.slice(0, separator.index);

        buffer = buffer.slice(
          separator.index + separator[0].length
        );

        let eventName = "message";
        const dataLines: string[] = [];

        for (const line of rawEvent.split(/\r?\n/)) {
          if (line.startsWith("event:")) {
            eventName = line.slice(6).trim();
          }

          if (line.startsWith("data:")) {
            dataLines.push(
              line.slice(5).replace(/^ /, "")
            );
          }
        }

        // Ignore heartbeat messages.
        if (!dataLines.length) continue;

        const data = JSON.parse(dataLines.join("\n"));

        const event: StreamEvent = {
          event: eventName,
          data,
        };

        onEvent(event);

        if (eventName === "execution_error") {
          throw new Error(
            data.message || "Agent execution failed."
          );
        }

        if (eventName === "result") {
          return data as T;
        }
      }

      if (done) break;
    }

    throw new Error(
      "Stream closed before execution completed."
    );
  } finally {
    try {
      await reader.cancel();
    } catch {
      // Connection may already be closed.
    }

    reader.releaseLock();
  }
}