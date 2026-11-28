import { document, image, page, pageNumber, text, view } from "pressjet";
import { describe, expect, it } from "vitest";

describe("builders", () => {
  it("drops nothing values and flattens nested lists", () => {
    const rows = ["a", "b"];
    const node = view(
      {},
      null,
      undefined,
      false,
      [rows.map((row) => text({}, row)), [[text({}, "c")]]],
      true && text({}, "d"),
    );
    expect(node.children.map((child) => (child.type === "text" ? child.children[0] : child.type))).toEqual([
      "a",
      "b",
      "c",
      "d",
    ]);
  });

  it("turns numbers inside text into strings", () => {
    expect(text({}, "Total: ", 42, " items").children).toEqual(["Total: ", "42", " items"]);
  });

  it("omits unset properties instead of sending null", () => {
    const node = page({ size: undefined, style: { padding: 4 } }, view({ fixed: undefined }));
    expect(JSON.stringify(node)).toBe(
      '{"type":"page","properties":{"style":{"padding":4}},"children":[{"type":"view","properties":{},"children":[]}]}',
    );
    expect(document({}).properties).toEqual({});
  });

  it("passes string image sources through and encodes bytes", () => {
    expect(image({ src: "data:image/png;base64,AAAA" }).properties.src).toBe("data:image/png;base64,AAAA");
    expect(image({ src: new Uint8Array([1, 2, 3]) }).properties.src).toBe("AQID");
    expect(image({ src: new Uint8Array([1, 2, 3]).buffer }).properties.src).toBe("AQID");
  });

  it("makes page numbers fixed by default with the default template", () => {
    expect(pageNumber()).toEqual({
      type: "text",
      properties: { fixed: true, pageNumberText: "{pageNumber} / {totalPages}" },
      children: [],
    });
    expect(pageNumber("{pageNumber}", { fixed: false }).properties.fixed).toBe(false);
  });
});
