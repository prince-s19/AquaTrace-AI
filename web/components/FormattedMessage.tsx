"use client";

import React from "react";

/**
 * Safe Markdown-lite renderer for Aqua AI replies.
 * Uses pure React JSX (zero dangerouslySetInnerHTML, zero external dependencies).
 * Supports:
 * - Archive/stale notice callout pill
 * - Short headings (### Heading or standalone **Heading**)
 * - Bulleted lists (-, *, •) with custom Grapefruit dot markers
 * - Numbered lists (1. ...) with clean counters
 * - Inline **bold** and `code` spans
 */

function renderInline(text: string, keyPrefix: string): React.ReactNode[] {
  const nodes: React.ReactNode[] = [];
  const pattern = /(\*\*[^*]+\*\*|`[^`]+`)/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let idx = 0;

  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIndex) {
      nodes.push(text.slice(lastIndex, match.index));
    }
    const token = match[0];
    if (token.startsWith("**") && token.endsWith("**")) {
      nodes.push(
        <strong key={`${keyPrefix}-b-${idx++}`} className="aqua-md-strong">
          {token.slice(2, -2)}
        </strong>,
      );
    } else if (token.startsWith("`") && token.endsWith("`")) {
      nodes.push(
        <code key={`${keyPrefix}-c-${idx++}`} className="aqua-md-code">
          {token.slice(1, -1)}
        </code>,
      );
    }
    lastIndex = match.index + token.length;
  }
  if (lastIndex < text.length) {
    nodes.push(text.slice(lastIndex));
  }
  return nodes;
}

const STALE_LINE_RE =
  /^(archive\/stale data notice|archive notice|stale data notice|this dataset is an archive snapshot|this comparison is based on an archive snapshot|பழைய\/காப்பகத் தரவு அறிவிப்பு)/i;

export function FormattedMessage({ text }: { text: string }) {
  const lines = text.replace(/\r\n/g, "\n").split("\n");
  const blocks: React.ReactNode[] = [];

  let listItems: string[] = [];
  let listType: "ul" | "ol" | null = null;
  let keyCounter = 0;

  const flushList = () => {
    if (!listType || listItems.length === 0) return;
    if (listType === "ul") {
      blocks.push(
        <ul key={`ul-${keyCounter++}`} className="aqua-md-list">
          {listItems.map((item, i) => (
            <li key={i}>{renderInline(item, `li-${keyCounter}-${i}`)}</li>
          ))}
        </ul>,
      );
    } else {
      blocks.push(
        <ol key={`ol-${keyCounter++}`} className="aqua-md-ol">
          {listItems.map((item, i) => (
            <li key={i}>{renderInline(item, `oi-${keyCounter}-${i}`)}</li>
          ))}
        </ol>,
      );
    }
    listItems = [];
    listType = null;
  };

  for (const rawLine of lines) {
    const trimmed = rawLine.trim();
    if (!trimmed) {
      flushList();
      continue;
    }

    // Bullet item: -, *, or •
    const bulletMatch = /^[-*•]\s+(.+)$/.exec(trimmed);
    if (bulletMatch) {
      const content = bulletMatch[1];
      if (STALE_LINE_RE.test(content.replace(/^\*\*|\*\*$/g, ""))) {
        flushList();
        blocks.push(
          <div key={`st-${keyCounter++}`} className="aqua-md-stale">
            {renderInline(content.replace(/^\*\*|\*\*$/g, ""), `st-${keyCounter}`)}
          </div>,
        );
        continue;
      }
      if (listType !== "ul") {
        flushList();
        listType = "ul";
      }
      listItems.push(content);
      continue;
    }

    // Numbered item: 1. ...
    const numMatch = /^\d+\.\s+(.+)$/.exec(trimmed);
    if (numMatch) {
      if (listType !== "ol") {
        flushList();
        listType = "ol";
      }
      listItems.push(numMatch[1]);
      continue;
    }

    flushList();

    // Markdown heading (## / ###)
    const headingMatch = /^#{1,4}\s+(.+)$/.exec(trimmed);
    if (headingMatch) {
      blocks.push(
        <div key={`h-${keyCounter++}`} className="aqua-md-heading">
          {renderInline(headingMatch[1], `hd-${keyCounter}`)}
        </div>,
      );
      continue;
    }

    // Standalone bold heading line: **Overview**
    const boldHeadingMatch = /^\*\*([^*:]+):?\*\*$/.exec(trimmed);
    if (boldHeadingMatch) {
      blocks.push(
        <div key={`bh-${keyCounter++}`} className="aqua-md-heading">
          {boldHeadingMatch[1]}
        </div>,
      );
      continue;
    }

    // Compact archive / stale notice callout
    if (STALE_LINE_RE.test(trimmed)) {
      blocks.push(
        <div key={`st-${keyCounter++}`} className="aqua-md-stale">
          {renderInline(trimmed.replace(/^\*\*|\*\*$/g, ""), `st-${keyCounter}`)}
        </div>,
      );
      continue;
    }

    blocks.push(
      <p key={`p-${keyCounter++}`} className="aqua-md-p">
        {renderInline(trimmed, `p-${keyCounter}`)}
      </p>,
    );
  }

  flushList();

  return <div className="aqua-md-root">{blocks}</div>;
}
