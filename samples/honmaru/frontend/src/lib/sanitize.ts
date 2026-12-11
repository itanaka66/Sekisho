import sanitizeHtml from "sanitize-html";

const ALLOWED_TAGS = [
  // block
  "address", "article", "aside", "blockquote", "details", "div", "dl",
  "dt", "dd", "figure", "figcaption", "footer", "h1", "h2", "h3", "h4",
  "h5", "h6", "header", "hr", "li", "main", "nav", "ol", "p", "pre",
  "section", "summary", "ul",
  // inline
  "a", "abbr", "b", "bdi", "bdo", "br", "cite", "code", "data", "del",
  "dfn", "em", "i", "ins", "kbd", "mark", "q", "rp", "rt", "ruby", "s",
  "samp", "small", "span", "strong", "sub", "sup", "time", "u", "var",
  // media
  "img",
  // table
  "caption", "col", "colgroup", "table", "tbody", "td", "tfoot", "th",
  "thead", "tr",
];

export function sanitizePostHtml(dirty: string): string {
  return sanitizeHtml(dirty, {
    allowedTags: ALLOWED_TAGS,
    allowedAttributes: {
      a: ["href", "title", "rel"],
      img: ["src", "alt", "width", "height"],
      td: ["colspan", "rowspan"],
      th: ["colspan", "rowspan", "scope"],
      "*": ["class", "id", "lang", "dir"],
    },
    // only https/http/mailto; javascript: is excluded
    allowedSchemes: ["https", "http", "mailto"],
    allowedSchemesByTag: {
      img: ["https", "http", "data"],
    },
    disallowedTagsMode: "discard",
    // strip on* attributes not covered by allowedAttributes
    allowedClasses: {},
  });
}
