import { Fragment } from "react";
import { wordsOf } from "../speech.js";
import { Marked } from "./bits.jsx";

// Text whose words brighten as they are read: the word being said glows, words already
// said stay bright, and words still to come wait dimmed.
export default function SpokenText({ text, id, at }) {
  const reading = at && at.id === id;
  return (
    <span className={reading ? "spoken reading" : "spoken"}>
      {wordsOf(text).map(({ word, start }, i) => (
        <Fragment key={start}>
          {i > 0 && " "}
          <span className={`w ${!reading ? "" : i === at.word ? "now" : i < at.word ? "said" : "next"}`}>
            <Marked text={word} />
          </span>
        </Fragment>
      ))}
    </span>
  );
}
