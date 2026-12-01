import { useEffect } from "react";
import { Link } from "react-router-dom";

export default function Privacy() {
  useEffect(() => {
    document.title = "Privacy · LearnBridge";
  }, []);

  return (
    <main id="main" className="page narrow">
      <h1>Privacy and Data Usage</h1>
      <p className="lead" style={{ color: "var(--ink-mid)", marginBottom: "1.5rem" }}>
        LearnBridge is an educational platform for multilingual diagnostic and practice learning in Indian schools.
        This page describes what data the software stores, where it goes, and how it is managed.
      </p>

      <section style={{ marginBottom: "2rem" }}>
        <h2>1. Information Stored by the Application</h2>
        <p><strong>Students (Learners):</strong></p>
        <ul>
          <li><strong>Profile:</strong> First name or nickname, school class level (Class 1 to 10), and current subject.</li>
          <li><strong>Student PIN:</strong> When joined to a class, learners set a 4 to 6 digit PIN. The PIN is hashed using Django&rsquo;s standard cryptographic hasher (PBKDF2 SHA-256) and stored as a one-way hash. The plain PIN is never stored, logged, or returned by any API. Learners studying without a class have no PIN.</li>
          <li><strong>Practice and Diagnostics:</strong> Questions answered, answer chosen, whether correct or incorrect, language displayed, language switch flags, word-support flags, learning phase (diagnostic, practice, self-paced, or test), and diagnostic skill mastery estimates. <em>Note: Response times are not measured or stored.</em></li>
          <li><strong>Tests and Self-Tests:</strong> Assigned classroom tests and student self-tests, generated question sets, submission timestamps, and scores.</li>
          <li>We do <em>not</em> collect student email addresses, phone numbers, passwords, or home addresses.</li>
        </ul>

        <p style={{ marginTop: "1rem" }}><strong>Teachers and Administrators:</strong></p>
        <ul>
          <li><strong>Account details:</strong> Username, securely hashed password (PBKDF2), and optional recovery email address used for password reset.</li>
          <li><strong>Classrooms and Teaching Materials:</strong> Classroom names, class codes, uploaded textbook text, extracted chapters, and teacher-approved questions.</li>
          <li><strong>Feedback:</strong> Voluntary ratings, comments, and decision-change feedback submitted via the feedback form.</li>
        </ul>

        <p style={{ marginTop: "1rem" }}><strong>Security and Brute-Force Defense:</strong></p>
        <ul>
          <li><strong>Rate Limit Counters:</strong> To protect teacher and student sign-ins from brute-force guessing, attempt counters are stored with SHA-256 hashes of client IP addresses and account identifiers. Plaintext IP addresses and passwords are never stored in rate limit tables. Expired records are purged automatically.</li>
        </ul>
      </section>

      <section style={{ marginBottom: "2rem" }}>
        <h2>2. Storage on the Device (Cookies and Local Storage)</h2>
        <ul>
          <li><strong>Cookies:</strong>
            <ul>
              <li><code>sessionid</code>: Keeps your teacher, administrator, or student session securely authenticated (expires after 8 hours by default, or 14 days when &ldquo;Keep me signed in&rdquo; is selected).</li>
              <li><code>csrftoken</code>: Protects forms and API requests against Cross-Site Request Forgery (CSRF).</li>
            </ul>
          </li>
          <li><strong>Browser Local Storage:</strong> Your visual theme preference (light or dark) is remembered locally. While taking an assigned or self-directed test, temporary in-progress answer drafts are saved in your browser&rsquo;s <code>localStorage</code> so answers are not lost if the page reloads, and are automatically removed when submitted. When teachers set a test, draft selections and configurations are similarly saved in local storage until the test is given or cleared.</li>
          <li>No advertising, analytics tracking, or third-party profiling cookies are used.</li>
        </ul>
      </section>

      <section style={{ marginBottom: "2rem" }}>
        <h2>3. Server Access Logs</h2>
        <p>
          Standard web server software (such as Gunicorn) running LearnBridge logs HTTP request lines to the server console. These logs include the connecting client IP address, timestamp, request method, path requested, and HTTP status code. These operational logs are managed directly by the server operator.
        </p>
      </section>

      <section style={{ marginBottom: "2rem" }}>
        <h2>4. Who Can See Your Data</h2>
        <ul>
          <li><strong>Students:</strong> See only their own current learning session, practice questions, and test scores.</li>
          <li><strong>Classroom Teachers:</strong> View diagnostic progress, answers, test scores, and recommendation overrides only for learners enrolled in their own classes.</li>
          <li><strong>Administrators:</strong> View system statistics, teacher accounts, school classes, and learners across the installation.</li>
        </ul>
      </section>

      <section style={{ marginBottom: "2rem" }}>
        <h2>5. External Services and Third Parties</h2>
        <ul>
          <li><strong>Google Fonts:</strong> Web fonts (<em>Anek Latin</em>, <em>Anek Devanagari</em>, and <em>Anek Kannada</em>) are loaded from Google Fonts (<code>fonts.googleapis.com</code> and <code>fonts.gstatic.com</code>) to display regional typography.</li>
          <li><strong>Online Text-to-Speech (TTS):</strong> When a device does not have regional voice synthesizers installed and online speech is enabled, question text is proxied through our server to Google TTS to generate pronunciation audio.</li>
          <li><strong>Gemini AI (Optional):</strong> If the server operator configures an API key, textbook passages and curriculum queries are sent to Google Gemini to retrieve relevant text and draft practice questions. Student personal data is never included in model prompts.</li>
        </ul>
      </section>

      <section style={{ marginBottom: "2rem" }}>
        <h2>6. Data Export, Deletion, and Backups</h2>
        <ul>
          <li><strong>Data Export:</strong> Teachers (for their class) and administrators (for the school) can download a portable JSON export of a student&rsquo;s profile, answers, test history, and overrides.</li>
          <li><strong>Live Deletion:</strong> Teachers and administrators can permanently delete a student record by typing the student&rsquo;s name to confirm. Deletion removes the learner profile, answers, and test attempts from the active database immediately.</li>
          <li><strong>Backups:</strong> Deleting a learner from the active database does not automatically modify past database backup files (such as <code>.sql</code> snapshots) or files that a teacher or administrator has previously exported and saved locally. Server administrators manage the lifecycle and retention of database backups.</li>
        </ul>
      </section>

      <section style={{ marginBottom: "2rem" }}>
        <h2>7. Server Operator Contact</h2>
        <p>
          LearnBridge is independent, open-source software installed and operated by individual schools, educators, or community organisations.
        </p>
        <div className="band tight" style={{ background: "var(--paper-2)", border: "1px solid var(--line)" }}>
          <p style={{ fontWeight: 600, margin: 0 }}>
            [OPERATOR CONTACT: Please replace this note with your institution or school name, contact email address, and physical address for privacy inquiries.]
          </p>
        </div>
      </section>

      <p style={{ marginTop: "2rem" }}>
        <Link to="/" className="btn outline">Back to Home</Link>
      </p>
    </main>
  );
}
