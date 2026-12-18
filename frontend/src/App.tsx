import { lazy, Suspense, useEffect, useState, type ReactNode } from "react";
import {
  Activity, BookOpen, Microscope, LayoutDashboard, Search,
  Bone, Layers, Clock, GitCompareArrows, FileText,
  ChevronRight, Menu, X, ArrowRight, Dna, Database,
  ShieldCheck, Brain, Upload,
  BarChart3, Network, RefreshCw
} from "lucide-react";
import "./App.css";
import AuthPanel from "./components/AuthPanel";

const AnatomyViewer = lazy(() => import("./components/AnatomyViewer"));

type Mode = "beginner" | "professional";
type Page =
  | "overview" | "sequence" | "tissue" | "simulation"
  | "vulnerability" | "evaluation" | "disease"
  | "mechanism" | "anatomy" | "timeline" | "compare" | "history";
type Level = "Primary" | "Reported" | "Uncommon";

type Disease = {
  name: string;
  aliases: string[];
  kind: string;
  agent: string;
  transmission: string;
  simple: string;
  technical: string;
  involvement: Record<string, Level>;
  mechanisms: { title: string; text: string }[];
  timeline: { year: string; event: string }[];
};

const navigation: {
  id: Page;
  label: string;
  icon: typeof Activity;
  group: string;
}[] = [
  { id: "overview", label: "Overview", icon: LayoutDashboard, group: "MAIN WORKSPACE" },
  { id: "sequence", label: "Sequence Analysis", icon: Dna, group: "RESEARCH TOOLS" },
  { id: "tissue", label: "Tissue Mapping", icon: Layers, group: "RESEARCH TOOLS" },
  { id: "simulation", label: "Compartment Simulation", icon: Activity, group: "RESEARCH TOOLS" },
  { id: "vulnerability", label: "Conserved Vulnerability", icon: ShieldCheck, group: "RESEARCH TOOLS" },
  { id: "evaluation", label: "Evaluation & Metrics", icon: BarChart3, group: "RESEARCH TOOLS" },
  { id: "disease", label: "Disease Explorer", icon: Search, group: "BIOLOGY EXPLORER" },
  { id: "mechanism", label: "Disease Mechanisms", icon: Network, group: "BIOLOGY EXPLORER" },
  { id: "anatomy", label: "3D Anatomy Explorer", icon: Bone, group: "BIOLOGY EXPLORER" },
  { id: "timeline", label: "Disease Timeline", icon: Clock, group: "BIOLOGY EXPLORER" },
  { id: "compare", label: "Disease Comparison", icon: GitCompareArrows, group: "BIOLOGY EXPLORER" },
  { id: "history", label: "Research History", icon: FileText, group: "ACCOUNT" },
];

const compartments = [
  { name: "Nasal", detail: "Upper respiratory compartment" },
  { name: "Lung", detail: "Lower respiratory compartment" },
  { name: "Gut", detail: "Gastrointestinal compartment" },
  { name: "CNS", detail: "Central nervous system" },
  { name: "Liver", detail: "Hepatic compartment" },
];

const DISEASES: Disease[] = [
  {
    name: "Influenza A",
    aliases: ["flu", "H1N1", "H3N2", "orthomyxovirus"],
    kind: "Virus",
    agent: "Influenza A virus (Orthomyxoviridae)",
    transmission: "Respiratory droplets and aerosols",
    simple: "Influenza A is a virus that causes the flu. It infects the nose, throat and lungs and spreads when people cough, sneeze or talk close together.",
    technical: "Segmented negative-sense RNA virus. Surface proteins hemagglutinin (HA) and neuraminidase (NA) define subtypes such as H1N1 and H3N2. Antigenic drift and reassortment drive seasonal and pandemic variation.",
    involvement: { Nasal: "Primary", Lung: "Primary", Gut: "Uncommon", CNS: "Uncommon", Liver: "Uncommon" },
    mechanisms: [
      { title: "Attachment", text: "HA binds sialic acid receptors on respiratory epithelial cells." },
      { title: "Replication", text: "The viral RNA is copied inside the host cell nucleus." },
      { title: "Release", text: "NA helps newly made virus particles leave the infected cell." },
      { title: "Host response", text: "Immune signalling causes fever, aches and airway inflammation." },
    ],
    timeline: [
      { year: "1918", event: "The 1918 influenza pandemic spreads worldwide." },
      { year: "1933", event: "Influenza A virus is first isolated from humans." },
      { year: "1945", event: "First inactivated influenza vaccine licensed for civilian use in the US." },
      { year: "2009", event: "WHO declares the H1N1 influenza pandemic." },
    ],
  },
  {
    name: "SARS-CoV-2",
    aliases: ["COVID-19", "COVID", "coronavirus", "betacoronavirus"],
    kind: "Virus",
    agent: "SARS-CoV-2 (Coronaviridae, betacoronavirus)",
    transmission: "Respiratory droplets and aerosols",
    simple: "SARS-CoV-2 is the virus that causes COVID-19. It mainly infects the airways and lungs, and in some people it affects other parts of the body too.",
    technical: "Enveloped positive-sense RNA virus. The spike protein binds the ACE2 receptor and is primed by host proteases such as TMPRSS2. Variants carry spike mutations that can change transmissibility and antibody recognition.",
    involvement: { Nasal: "Primary", Lung: "Primary", Gut: "Reported", CNS: "Reported", Liver: "Reported" },
    mechanisms: [
      { title: "Entry", text: "Spike binds ACE2 on host cells, then the viral membrane fuses with the cell." },
      { title: "Replication", text: "The virus makes copies of its RNA in the cell cytoplasm." },
      { title: "Inflammation", text: "Strong immune responses can damage lung tissue in severe cases." },
      { title: "Multi-organ effects", text: "Effects outside the lungs have been reported in some patients." },
    ],
    timeline: [
      { year: "Dec 2019", event: "First cases are reported in Wuhan, China." },
      { year: "Jan 2020", event: "The viral genome sequence is shared publicly." },
      { year: "Mar 2020", event: "WHO characterises COVID-19 as a pandemic." },
      { year: "Dec 2020", event: "First mass vaccination campaigns begin." },
    ],
  },
  {
    name: "Tuberculosis",
    aliases: ["TB", "Mycobacterium tuberculosis", "TB infection"],
    kind: "Bacterium",
    agent: "Mycobacterium tuberculosis",
    transmission: "Airborne droplet nuclei from people with active lung disease",
    simple: "Tuberculosis (TB) is a bacterial infection that usually affects the lungs. It spreads through the air and can stay quiet in the body for years before causing illness.",
    technical: "Slow-growing intracellular bacterium with a lipid-rich cell wall. It survives inside macrophages and is contained in granulomas. Latent infection can reactivate. Treatment needs multi-drug regimens over months.",
    involvement: { Nasal: "Uncommon", Lung: "Primary", Gut: "Reported", CNS: "Reported", Liver: "Reported" },
    mechanisms: [
      { title: "Inhalation", text: "Bacteria reach the small air sacs of the lung." },
      { title: "Macrophage infection", text: "The bacteria survive inside immune cells called macrophages." },
      { title: "Granuloma formation", text: "The immune system walls off the bacteria in tissue structures called granulomas." },
      { title: "Reactivation or spread", text: "If containment fails, disease can progress in the lung or reach other organs." },
    ],
    timeline: [
      { year: "1882", event: "Robert Koch announces the discovery of the TB bacterium." },
      { year: "1921", event: "The BCG vaccine is first used in humans." },
      { year: "1944", event: "Streptomycin is first used to treat TB." },
      { year: "1993", event: "WHO declares TB a global health emergency." },
    ],
  },
];

const LEVEL_ORDER: Level[] = ["Primary", "Reported", "Uncommon"];
const EVIDENCE_COLORS: Record<Level, string> = {
  Primary: "#e47877",
  Reported: "#e6b968",
  Uncommon: "#72aee0",
};

function App() {
  const [mode, setMode] = useState<Mode | null>(null);
  const [authOpen, setAuthOpen] = useState(false);
  const [page, setPage] = useState<Page>("overview");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [missing, setMissing] = useState("");
  const [disease, setDisease] = useState("Influenza A");
  const [fileName, setFileName] = useState("");
  const [fileInfo, setFileInfo] = useState("");
  const [firstDisease, setFirstDisease] = useState("Influenza A");
  const [secondDisease, setSecondDisease] = useState("SARS-CoV-2");
  const [history, setHistory] = useState<{ name: string; time: string }[]>([]);

  const [load, setLoad] = useState<number[]>([5, 0, 0, 0, 0]);
  const [running, setRunning] = useState(false);
  const [tick, setTick] = useState(0);
  const [growth, setGrowth] = useState(0.15);
  const [coupling, setCoupling] = useState(0.3);

  const isPro = mode === "professional";
  const currentTitle = navigation.find(item => item.id === page)?.label ?? "Overview";
  const current = DISEASES.find(d => d.name === disease) ?? DISEASES[0];
  const searchResults = search.trim()
    ? DISEASES.filter(profile => [
      profile.name,
      ...profile.aliases,
      profile.kind,
      profile.agent,
      profile.transmission,
      profile.simple,
      profile.technical,
      ...Object.keys(profile.involvement),
      ...profile.mechanisms.flatMap(mechanism => [mechanism.title, mechanism.text]),
      ...profile.timeline.flatMap(event => [event.year, event.event]),
    ].join(" ").toLowerCase().includes(search.trim().toLowerCase()))
    : DISEASES;
  const a = DISEASES.find(d => d.name === firstDisease) ?? DISEASES[0];
  const b = DISEASES.find(d => d.name === secondDisease) ?? DISEASES[1];
  const shared = compartments
    .filter(c => a.involvement[c.name] === "Primary" && b.involvement[c.name] === "Primary")
    .map(c => c.name);

  useEffect(() => {
    if (!running) return;
    const id = setInterval(() => {
      setLoad(prev =>
        prev.map((v, i) => {
          const inflow = i > 0 ? coupling * prev[i - 1] * 0.1 : 0;
          const next = v + growth * v * (1 - v / 100) + inflow;
          return Math.min(100, Math.max(0, next));
        })
      );
      setTick(t => t + 1);
    }, 400);
    return () => clearInterval(id);
  }, [running, growth, coupling]);

  function resetSimulation() {
    setRunning(false);
    setTick(0);
    setLoad([5, 0, 0, 0, 0]);
  }

  function goTo(next: Page) {
    setPage(next);
    setMobileOpen(false);
  }

  function explore(name: string) {
    setDisease(name);
    setMissing("");
    setHistory(h => [{ name, time: new Date().toLocaleTimeString() }, ...h].slice(0, 20));
  }

  function runSearch() {
    const firstResult = searchResults[0];
    if (firstResult) explore(firstResult.name);
    else setMissing(search.trim());
  }

  if (authOpen) {
    return <AuthPanel onBack={() => setAuthOpen(false)} />;
  }

  if (!mode) {
    return (
      <main className="welcome">
        <nav className="welcome-nav">
          <div className="brand">
            <span className="brand-icon"><Activity /></span>
            BIOTRACE
          </div>
          <div className="welcome-nav-actions">
            <span className="nav-caption">BIOLOGICAL RESEARCH & EXPLORATION</span>
            <button className="welcome-auth-link" onClick={() => setAuthOpen(true)}>Sign in</button>
          </div>
        </nav>

        <section className="welcome-content">
          <div className="eyebrow"><span className="status-dot" /> A NEW WAY TO EXPLORE BIOLOGY</div>
          <h1>Understand disease.<br /><em>Explore the science.</em></h1>
          <p className="welcome-description">
            An interactive platform for exploring diseases, human anatomy,
            biological mechanisms and scientific research.
          </p>

          <h2 className="choose-title">How would you like to explore BIOTRACE?</h2>

          <div className="mode-grid">
            <button className="mode-card" onClick={() => setMode("beginner")}>
              <span className="mode-icon"><BookOpen /></span>
              <span className="mode-tag">PUBLIC EXPERIENCE</span>
              <strong>I'm here to learn</strong>
              <span className="mode-description">
                Understand diseases through clear explanations and visual learning.
              </span>
              <span className="mode-link">Enter learning mode <ArrowRight size={17} /></span>
            </button>

            <button className="mode-card featured" onClick={() => setMode("professional")}>
              <span className="mode-icon"><Microscope /></span>
              <span className="mode-tag">ADVANCED EXPERIENCE</span>
              <strong>I'm here to research</strong>
              <span className="mode-description">
                Explore scientific evidence, datasets and computational research tools.
              </span>
              <span className="mode-link">Enter research mode <ArrowRight size={17} /></span>
            </button>
          </div>
          <p className="welcome-footnote">
            No professional verification required. Choose the experience that suits you.
          </p>
        </section>
        <footer className="welcome-footer">
          BIOTRACE <span>·</span> Biological Tracking &amp; Research Analysis Computational Environment
        </footer>
      </main>
    );
  }

  return (
    <div className="app-shell">
      {mobileOpen && (
        <button className="mobile-backdrop" onClick={() => setMobileOpen(false)} aria-label="Close menu" />
      )}

      <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
        <div className="sidebar-brand">
          <span className="brand-icon"><Activity /></span>
          <div><strong>BIOTRACE</strong><small>RESEARCH PLATFORM</small></div>
          <button className="mobile-close" aria-label="Close navigation menu" onClick={() => setMobileOpen(false)}><X /></button>
        </div>

        <div className="mode-indicator">
          <span className="mode-indicator-dot" />
          {isPro ? "ADVANCED RESEARCH MODE" : "PUBLIC LEARNING MODE"}
        </div>

        <nav className="side-nav">
          {["MAIN WORKSPACE", "RESEARCH TOOLS", "BIOLOGY EXPLORER", "ACCOUNT"].map(group => (
            <div className="nav-group" key={group}>
              <div className="nav-label">{group}</div>
              {navigation.filter(item => item.group === group).map(item => {
                const Icon = item.icon;
                return (
                  <button
                    key={item.id}
                    className={`nav-item ${page === item.id ? "active" : ""}`}
                    onClick={() => goTo(item.id)}
                  >
                    <Icon size={18} />
                    <span>{item.label}</span>
                    {page === item.id && <span className="active-mark" />}
                  </button>
                );
              })}
            </div>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-note"><ShieldCheck size={17} /><span>Evidence-led information</span></div>
          <button className="mode-switch" onClick={() => setMode(null)}>
            Switch experience <ArrowRight size={15} />
          </button>
          <small>BIOTRACE · Research platform</small>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <button className="mobile-menu" aria-label="Open navigation menu" onClick={() => setMobileOpen(true)}><Menu /></button>
          <div className="breadcrumbs">
            BIOTRACE <ChevronRight size={14} /> <strong>{currentTitle}</strong>
          </div>
          <div className="topbar-right">
            <span className="online-indicator"><span /> Frontend preview</span>
            <div className="avatar">{isPro ? "R" : "L"}</div>
          </div>
        </header>

        <div className="page-content">
          {page === "overview" && (
            <>
              <PageIntro
                eyebrow="YOUR BIOTRACE WORKSPACE"
                title={isPro ? "Research overview" : "Explore and understand"}
                description={isPro
                  ? "Explore biological evidence and computational research tools."
                  : "Discover how diseases work and how they affect the human body."}
              />
              <section className="hero-panel">
                <div className="hero-copy">
                  <span className="hero-kicker">BIOTRACE BIOLOGY EXPLORER</span>
                  <h2>Explore a disease.<br />Understand the biology.</h2>
                  <p>Explore disease background, biological mechanisms, tissue involvement and scientific evidence.</p>
                  <button className="primary-button" onClick={() => goTo("disease")}>
                    Explore diseases <ArrowRight size={17} />
                  </button>
                </div>
                <div className="hero-art">
                  <div className="orbit orbit-one" />
                  <div className="orbit orbit-two" />
                  <div className="hero-symbol"><Dna size={76} /></div>
                  <span className="orbit-label label-one">BIOLOGY</span>
                  <span className="orbit-label label-two">EVIDENCE</span>
                </div>
              </section>

              <div className="metrics-grid">
                <Metric icon={<Dna />} label="Research modules" value="06" note="Core computational modules" />
                <Metric icon={<Layers />} label="Compartments" value={String(compartments.length).padStart(2, "0")} note="Anatomical regions" />
                <Metric icon={<Database />} label="Disease library" value={String(DISEASES.length).padStart(2, "0")} note="Built-in educational profiles" />
                <Metric icon={<FileText />} label="Explored this session" value={String(history.length).padStart(2, "0")} note="See Research History" />
              </div>

              <div className="section-heading"><div><h2>Explore BIOTRACE</h2><p>Choose a research area to continue.</p></div></div>
              <div className="feature-grid">
                <Feature icon={<Dna />} title="Sequence analysis" text="Explore the FASTA input interface." onClick={() => goTo("sequence")} />
                <Feature icon={<Layers />} title="Tissue mapping" text="See which tissues each disease affects." onClick={() => goTo("tissue")} />
                <Feature icon={<Activity />} title="Simulation" text="Run the illustrative compartment model." onClick={() => goTo("simulation")} />
                <Feature icon={<ShieldCheck />} title="Conserved vulnerability" text="Review conservation evidence." onClick={() => goTo("vulnerability")} />
                <Feature icon={<BarChart3 />} title="Evaluation" text="Explore benchmark reporting." onClick={() => goTo("evaluation")} />
                <Feature icon={<GitCompareArrows />} title="Compare diseases" text="Put two diseases side by side." onClick={() => goTo("compare")} />
              </div>

              <Notice text="Disease profiles are general educational background. Simulation values are illustrative, not validated predictions or clinical findings." />
            </>
          )}

          {page === "sequence" && (
            <PageIntro eyebrow="BIOINFORMATICS WORKSPACE" title="Sequence analysis" description="Explore the interface for submitting and inspecting FASTA sequence files.">
              <div className="content-card">
                <CardTopline title="FASTA input" tag="Frontend demonstration" />
                <div className="upload-zone">
                  <Upload size={36} />
                  <h3>Sequence file workspace</h3>
                  <p>Select a FASTA file to preview its filename. No biological analysis is performed here.</p>
                  <label className="primary-button upload-button">
                    Choose FASTA file
                    <input
                      type="file"
                      accept=".fasta,.fa,.fna,.fas,.txt"
                      hidden
                      onChange={event => {
                        const file = event.target.files?.[0];
                        setFileName(file?.name ?? "");
                        if (file) {
                          const size = file.size < 1024
                            ? `${file.size} B`
                            : file.size < 1024 * 1024
                              ? `${(file.size / 1024).toFixed(1)} KB`
                              : `${(file.size / (1024 * 1024)).toFixed(1)} MB`;
                          setFileInfo(`${size} · ${file.type || "FASTA/text file"}`);
                        } else {
                          setFileInfo("");
                        }
                      }}
                    />
                  </label>
                  {fileName && (
                    <div className="file-selected">
                      <FileText size={17} />
                      <div><strong>{fileName}</strong><span>{fileInfo}</span></div>
                    </div>
                  )}
                </div>
              </div>
              <div className="content-card">
                <h3>Analysis workflow</h3>
                <Workflow number="01" title="Input validation" text="Check file format and sequence structure." />
                <Workflow number="02" title="Sequence inspection" text="Prepare sequence information for analysis." />
                <Workflow number="03" title="Evidence assessment" text="Present source and uncertainty information." />
                <Workflow number="04" title="Research report" text="Display validated results and evaluation metadata." />
              </div>
            </PageIntro>
          )}

          {page === "tissue" && (
            <PageIntro eyebrow="HOST TISSUE MAPPING" title="Tissue mapping" description="See how strongly each of the five compartments is involved for a chosen disease.">
              <DiseaseSelect label="Disease" value={disease} onChange={explore} />
              <div className="content-card">
                <CardTopline title={`${current.name} compartments`} tag="General background" />
                {compartments.map(item => (
                  <div className="tissue-row" key={item.name}>
                    <div className="tissue-info"><strong>{item.name}</strong><span>{item.detail}</span></div>
                    <span className="status-tag">{current.involvement[item.name]}</span>
                  </div>
                ))}
                <div className="info-grid">
                  <Info label="Evidence records" value="Curated profile only" />
                  <Info label="Study counts" value="Not available — deliberately not fabricated" />
                  <Info label="Source references" value="General public-health and peer-reviewed references required" />
                  <Info label="3D link" value="Open Anatomy Explorer and enable disease overlay" />
                </div>
                <Notice text="Levels describe general published background: Primary means a main site, Reported means documented in some patients, Uncommon means rare or limited. They are not predictions for any person." />
              </div>
            </PageIntro>
          )}

          {page === "simulation" && (
            <PageIntro eyebrow="COMPUTATIONAL MODELLING" title="Compartment simulation" description="Run a toy model of load spreading between five linked compartments.">
              <div className="content-card">
                <CardTopline title="Model controls" tag="Illustrative only" />
                <div className="info-grid">
                  <Info label="Model framework" value="Toy chain model" />
                  <Info label="Time step" value={`Step ${tick}`} />
                  <Info label="Growth rate" value={growth.toFixed(2)} />
                  <Info label="Coupling" value={coupling.toFixed(2)} />
                </div>
                <label>Growth rate</label>
                <input type="range" min="0.05" max="0.5" step="0.01" value={growth} onChange={e => setGrowth(Number(e.target.value))} style={{ width: "100%" }} />
                <label>Coupling between compartments</label>
                <input type="range" min="0" max="1" step="0.05" value={coupling} onChange={e => setCoupling(Number(e.target.value))} style={{ width: "100%" }} />
                <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 12 }}>
                  <button className="primary-button" onClick={() => setRunning(!running)}>
                    <Activity size={16} /> {running ? "Pause" : "Start"}
                  </button>
                  <button className="secondary-button" onClick={resetSimulation}>
                    <RefreshCw size={16} /> Reset
                  </button>
                </div>
              </div>
              <div className="content-card">
                <h3>Compartment levels (0 to 100)</h3>
                {compartments.map((item, i) => (
                  <div key={item.name} style={{ marginBottom: 14 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: 14 }}>
                      <strong>{item.name}</strong><span>{load[i].toFixed(1)}</span>
                    </div>
                    <div style={{ height: 10, borderRadius: 6, background: "rgba(128,128,128,0.25)", overflow: "hidden" }}>
                      <div style={{ height: "100%", width: `${load[i]}%`, background: "#4f8cff", transition: "width 0.3s" }} />
                    </div>
                  </div>
                ))}
                <Notice text="This toy model is not calibrated to any real disease. It only shows how coupling and growth change a chain of linked compartments." />
              </div>
            </PageIntro>
          )}

          {page === "vulnerability" && (
            <PageIntro eyebrow="CONSERVATION RESEARCH" title="Conserved vulnerability" description="Review conservation evidence, source provenance and scientific uncertainty.">
              <div className="feature-grid">
                <InfoCard icon={<ShieldCheck />} title="Biological conservation" text="Conserved regions or mechanisms are studied because they may persist across related organisms or over time." />
                <InfoCard icon={<Database />} title="Reference coverage" text="No reference dataset is bundled in this frontend; conservation claims remain missing rather than estimated." />
                <InfoCard icon={<Brain />} title="Confidence and uncertainty" text="Educational explanations distinguish established biological principles from unresolved or unverified findings." />
                <InfoCard icon={<FileText />} title="Evidence provenance" text="A complete record requires a named dataset, release date, source reference, and review method." />
              </div>
              <div className="metrics-grid">
                <Metric icon={<Database />} label="Reference dataset" value="Missing" note="No conservation dataset is connected" />
                <Metric icon={<ShieldCheck />} label="Conserved features" value="Pending" note="No values inferred or fabricated" />
                <Metric icon={<Clock />} label="Historical coverage" value="Pending" note="Source chronology unavailable" />
                <Metric icon={<BarChart3 />} label="Data quality" value="Unknown" note="Requires documented provenance" />
              </div>
              <div className="content-card">
                <h3>What can be explored now</h3>
                <Workflow number="01" title="Define conservation" text="A retained biological feature across species, lineages or documented observations." />
                <Workflow number="02" title="Review scientific purpose" text="Conservation can guide high-level comparative research, while context and exceptions remain essential." />
                <Workflow number="03" title="Check data availability" text="Dataset identity, sample scope and reference coverage must be visible before analysis is shown." />
                <Workflow number="04" title="Limit interpretation" text="Conservation alone does not establish function, clinical relevance or vulnerability." />
              </div>
              <Notice text="This is an evidence-reporting framework, not a tool for designing immune escape or engineering pathogens." />
            </PageIntro>
          )}

          {page === "evaluation" && (
            <PageIntro eyebrow="MODEL PERFORMANCE" title="Evaluation & metrics" description="Explore the reporting framework for retrospective temporal-holdout evaluation.">
              <div className="metrics-grid">
                <Metric icon={<BarChart3 />} label="AUROC" value="Pending" note="Validated evaluation required" />
                <Metric icon={<Activity />} label="Recall" value="Pending" note="Held-out test data required" />
                <Metric icon={<Database />} label="Baseline" value="Pending" note="Random baseline comparison" />
                <Metric icon={<ShieldCheck />} label="Leakage audit" value="Pending" note="Temporal split verification" />
              </div>
              <div className="content-card">
                <h3>Evaluation protocol</h3>
                <Workflow number="01" title="Historical training data" text="Use data available before the selected cutoff." />
                <Workflow number="02" title="Temporal holdout" text="Reserve later historical observations for testing." />
                <Workflow number="03" title="Baseline comparison" text="Compare performance with a random baseline." />
                <Workflow number="04" title="Transparent reporting" text="Report AUROC, Recall, dataset dates and limitations." />
              </div>
            </PageIntro>
          )}

          {page === "disease" && (
            <PageIntro eyebrow="KNOWLEDGE LIBRARY" title="Disease explorer" description="Search the starter library by disease, organism, transmission, body compartment, mechanism, or historical milestone.">
              <div className="search-panel">
                <label htmlFor="disease-search">Search disease profiles</label>
                <div className="search-row">
                  <Search />
                  <input
                    id="disease-search"
                    value={search}
                    onChange={e => { setSearch(e.target.value); setMissing(""); }}
                    onKeyDown={e => { if (e.key === "Enter") runSearch(); }}
                    placeholder="Try flu, coronavirus, lung, airborne..."
                    aria-describedby="disease-search-scope"
                  />
                  <button className="primary-button" onClick={runSearch} disabled={searchResults.length === 0}>Open first match</button>
                </div>
                <p className="search-scope" id="disease-search-scope">
                  Local search across {DISEASES.length} educational profiles; it does not search the web or an external medical database.
                </p>
                <div className="disease-search-results" aria-live="polite">
                  <span className="disease-search-count">{search.trim() ? `${searchResults.length} matching profile${searchResults.length === 1 ? "" : "s"}` : "Starter profiles"}</span>
                  {searchResults.map(profile => (
                    <button
                      type="button"
                      key={profile.name}
                      className={`disease-search-result ${disease === profile.name ? "selected" : ""}`}
                      onClick={() => explore(profile.name)}
                    >
                      <strong>{profile.name}</strong>
                      <span>{profile.kind} · {profile.agent}</span>
                    </button>
                  ))}
                  {search.trim() && searchResults.length === 0 && (
                    <p className="disease-search-empty">No profile matches “{search.trim()}”. Try a disease name, agent, organ, mechanism, or transmission term.</p>
                  )}
                </div>
                {missing && <Notice text={`"${missing}" is not in the built-in library yet. Try one of the topics above.`} />}
              </div>
              <div className="content-card">
                <CardTopline title={current.name} tag={current.kind} />
                <p>{isPro ? current.technical : current.simple}</p>
                <div className="info-grid">
                  <Info label="Agent" value={current.agent} />
                  <Info label="Transmission" value={current.transmission} />
                  <Info label="Main sites" value={compartments.filter(c => current.involvement[c.name] === "Primary").map(c => c.name).join(", ")} />
                  <Info label="Timeline events" value={String(current.timeline.length)} />
                </div>
                <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 12 }}>
                  <button className="secondary-button" onClick={() => goTo("mechanism")}>Mechanisms <ArrowRight size={16} /></button>
                  <button className="secondary-button" onClick={() => goTo("tissue")}>Tissues <ArrowRight size={16} /></button>
                  <button className="secondary-button" onClick={() => goTo("timeline")}>Timeline <ArrowRight size={16} /></button>
                </div>
                <Notice text="General educational background. Check primary sources such as WHO, CDC or peer-reviewed papers before relying on it." />
              </div>
              <section className="content-card evidence-chart-card">
                <h3>Recorded tissue-evidence categories</h3>
                <p>Counts across five named compartments. Categories are not probabilities, prevalence, or individual risk.</p>
                <EvidenceChart diseases={[current]} />
              </section>
            </PageIntro>
          )}

          {page === "mechanism" && (
            <PageIntro eyebrow="BIOLOGICAL EXPLORATION" title="Disease mechanisms" description="Explore how a disease affects biological systems, tissues and organs.">
              <DiseaseSelect label="Disease" value={disease} onChange={explore} />
              <div className="content-card">
                <CardTopline title={`${current.name} step by step`} tag="General background" />
                {[
                  ["General biological background", `${current.simple}`],
                  ["Relevant biological structure", `${current.agent}.`],
                  ["Host biological context", "The response depends on tissue, immune state, and host physiology; general biology cannot predict an individual outcome."],
                  ["Relevant anatomical structures", `Primary compartment context: ${compartments.filter(c => current.involvement[c.name] === "Primary").map(c => c.name).join(", ") || "Not established in this library"}.`],
                  ["Tissue involvement", compartments.map(c => `${c.name}: ${current.involvement[c.name]}`).join(" · ")],
                  ["Organ-system relationships", "Respiratory, gastrointestinal, neurological and hepatic categories are used as educational links, not as proof of a diagnosis."],
                  ["Established consequences", current.mechanisms.map(m => m.title).join(" → ")],
                  ["Published evidence", "The starter library provides curated high-level observations. It does not verify prevalence or contain study-level evidence records."],
                  ["Evidence uncertainty", "Reported involvement can vary by study population, severity and assay; absence of a category is not evidence of absence."],
                  ["Limitations", "This sequence is educational and retrospective. It is not a clinical pathway, pathogen-engineering guide or diagnostic tool."],
                ].map(([title, text], i) => (
                  <Workflow key={title} number={String(i + 1).padStart(2, "0")} title={title} text={text} />
                ))}
              </div>
              <div className="feature-grid">
                <InfoCard icon={<Dna />} title="Biological background" text="Understand documented disease background." />
                <InfoCard icon={<Layers />} title="Tissue involvement" text="Review research about tissues and organs." />
                <InfoCard icon={<Brain />} title="Host systems" text="Explore relevant human biological systems." />
                <InfoCard icon={<Database />} title="Evidence and uncertainty" text="Separate established findings from unresolved questions." />
              </div>
            </PageIntro>
          )}

          {page === "anatomy" && (
            <PageIntro eyebrow="INTERACTIVE ANATOMY" title="3D anatomy explorer" description="Rotate, zoom, select structures, and review general disease evidence categories. The original 3D schematic is illustrative, not a validated anatomical model.">
              <Suspense fallback={<div className="content-card" role="status">Loading the interactive anatomy viewer…</div>}>
                <AnatomyViewer
                  diseaseName={disease}
                  diseaseOptions={DISEASES}
                  onDiseaseChange={explore}
                  isProfessional={isPro}
                />
              </Suspense>
            </PageIntro>
          )}

          {page === "timeline" && (
            <PageIntro eyebrow="HISTORICAL RESEARCH" title="Disease timeline" description="Explore how scientific understanding develops through historical milestones.">
              <DiseaseSelect label="Disease" value={disease} onChange={explore} />
              <div className="content-card">
                <CardTopline title={`${current.name} timeline`} tag="Key milestones" />
                <div className="scientific-timeline" aria-label={`${current.name} historical timeline`}>
                  {current.timeline.map((t, i) => (
                    <article className="timeline-event" key={`${t.year}-${i}`}>
                      <span className="timeline-node" />
                      <time>{t.year}</time>
                      <h3>{t.event}</h3>
                      <span className="timeline-category">Historical milestone</span>
                    </article>
                  ))}
                </div>
                <Notice text="Milestones are summarised from general public-health history. Confirm dates in primary sources before citing them." />
              </div>
            </PageIntro>
          )}

          {page === "compare" && (
            <PageIntro eyebrow="COMPARATIVE BIOLOGY" title="Disease comparison laboratory" description="Compare the starter profiles across pathogen type, transmission, mechanisms, timeline records, and categorized tissue evidence.">
              <div className="compare-grid">
                <DiseaseSelect label="First disease" value={firstDisease} onChange={setFirstDisease} />
                <DiseaseSelect label="Second disease" value={secondDisease} onChange={setSecondDisease} />
              </div>
              <div className="compare-grid">
                {[a, b].map(d => (
                  <div className="content-card" key={d.name}>
                    <CardTopline title={d.name} tag={d.kind} />
                    <div className="info-grid">
                      <Info label="Agent" value={d.agent} />
                      <Info label="Transmission" value={d.transmission} />
                      {LEVEL_ORDER.map(level => (
                        <Info
                          key={level}
                          label={level}
                          value={compartments.filter(c => d.involvement[c.name] === level).map(c => c.name).join(", ") || "None"}
                        />
                      ))}
                    </div>
                  </div>
                ))}
              </div>
              <div className="content-card">
                <h3>Comparison summary</h3>
                <div className="info-grid">
                  <Info label="Same type of agent" value={a.kind === b.kind ? `Yes (${a.kind})` : `No (${a.kind} vs ${b.kind})`} />
                  <Info label="Shared primary sites" value={shared.length ? shared.join(", ") : "None"} />
                  <Info label={`${a.name} mechanism entries`} value={String(a.mechanisms.length)} />
                  <Info label={`${b.name} mechanism entries`} value={String(b.mechanisms.length)} />
                  <Info label={`${a.name} timeline entries`} value={String(a.timeline.length)} />
                  <Info label={`${b.name} timeline entries`} value={String(b.timeline.length)} />
                </div>
              </div>
              <div className="content-card evidence-chart-card">
                <h3>Compartment evidence comparison</h3>
                <p>Each tile shows the profile's evidence category for one compartment. These categories are not infection probabilities.</p>
                <EvidenceChart diseases={[a, b]} />
              </div>
              <div className="compare-grid">
                {[a, b].map(profile => (
                  <div className="content-card" key={`${profile.name}-mechanisms`}>
                    <CardTopline title={`${profile.name} mechanisms`} tag={`${profile.mechanisms.length} educational steps`} />
                    {profile.mechanisms.map((mechanism, index) => (
                      <Workflow
                        key={mechanism.title}
                        number={String(index + 1).padStart(2, "0")}
                        title={mechanism.title}
                        text={mechanism.text}
                      />
                    ))}
                    <CardTopline title="Timeline highlights" tag={`${profile.timeline.length} entries`} />
                    {profile.timeline.map(event => (
                      <Workflow key={event.year} number={event.year} title={event.year} text={event.event} />
                    ))}
                  </div>
                ))}
              </div>
            </PageIntro>
          )}

          {page === "history" && (
            <PageIntro eyebrow="YOUR ACTIVITY" title="Research history" description="Diseases you explored in this session.">
              {history.length === 0 ? (
                <div className="empty-state large">
                  <FileText size={38} />
                  <strong>No explored diseases yet</strong>
                  <span>Open Disease Explorer and pick a disease. It will appear here.</span>
                </div>
              ) : (
                <div className="content-card">
                  <CardTopline title="This session" tag={`${history.length} entries`} />
                  {history.map((h, i) => (
                    <div className="tissue-row" key={`${h.name}-${i}`}>
                      <div className="tissue-info"><strong>{h.name}</strong><span>Explored at {h.time}</span></div>
                      <button className="secondary-button" onClick={() => { explore(h.name); goTo("disease"); }}>Open</button>
                    </div>
                  ))}
                  <button className="secondary-button" onClick={() => setHistory([])}>Clear history</button>
                </div>
              )}
              <Notice text="History is kept only while this page is open. Saving it permanently needs account and database integration." />
            </PageIntro>
          )}

          <footer className="page-footer">
            BIOTRACE · Educational and computational research platform
            <span>Scientific information requires source validation.</span>
          </footer>
        </div>
      </main>
    </div>
  );
}

function PageIntro({ eyebrow, title, description, children }: {
  eyebrow: string; title: string; description: string; children?: ReactNode;
}) {
  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">{eyebrow}</div>
          <h1>{title}</h1>
          <p>{description}</p>
        </div>
      </div>
      {children}
    </>
  );
}

function DiseaseSelect({ label, value, onChange }: {
  label: string; value: string; onChange: (value: string) => void;
}) {
  return (
    <div className="content-card">
      <label>{label}</label>
      <select value={value} onChange={e => onChange(e.target.value)}>
        {DISEASES.map(d => <option key={d.name}>{d.name}</option>)}
      </select>
    </div>
  );
}

function EvidenceChart({ diseases }: { diseases: Disease[] }) {
  const startX = 205;
  const stepWidth = 48;
  const chartHeight = 56 * diseases.length + 48;
  const chartBottom = chartHeight - 22;

  return (
    <div className="evidence-chart">
      <svg
        viewBox={`0 0 590 ${chartHeight}`}
        role="img"
        aria-label={`Counts of evidence categories across five compartments for ${diseases.map(profile => profile.name).join(" and ")}`}
      >
        <text className="evidence-chart-axis-title" x={startX} y="14">Compartments in each category</text>
        {[0, 1, 2, 3, 4, 5].map(count => (
          <g key={count}>
            <line
              x1={startX + count * stepWidth}
              y1="25"
              x2={startX + count * stepWidth}
              y2={chartBottom}
              className="evidence-chart-gridline"
            />
            <text
              className="evidence-chart-tick"
              x={startX + count * stepWidth}
              y={chartBottom + 15}
              textAnchor="middle"
            >
              {count}
            </text>
          </g>
        ))}
        {diseases.map((profile, rowIndex) => {
          const y = 33 + rowIndex * 56;
          let previousCount = 0;
          const segments = LEVEL_ORDER.map(level => {
            const count = compartments.filter(compartment => profile.involvement[compartment.name] === level).length;
            const segment = { level, count, x: startX + previousCount * stepWidth };
            previousCount += count;
            return segment;
          });

          return (
            <g key={profile.name}>
              <text className="evidence-chart-profile" x="0" y={y + 17}>{profile.name}</text>
              <rect
                x={startX}
                y={y}
                width={compartments.length * stepWidth}
                height="24"
                rx="5"
                className="evidence-chart-track"
              />
              {segments.filter(segment => segment.count > 0).map(segment => (
                <rect
                  key={segment.level}
                  x={segment.x}
                  y={y}
                  width={segment.count * stepWidth}
                  height="24"
                  fill={EVIDENCE_COLORS[segment.level]}
                >
                  <title>{`${segment.level}: ${segment.count} compartment${segment.count === 1 ? "" : "s"}`}</title>
                </rect>
              ))}
            </g>
          );
        })}
      </svg>
      <div className="evidence-chart-legend">
        {LEVEL_ORDER.map(level => (
          <span key={level}><i style={{ backgroundColor: EVIDENCE_COLORS[level] }} />{level}</span>
        ))}
      </div>
    </div>
  );
}

function Feature({ icon, title, text, onClick }: {
  icon: ReactNode; title: string; text: string; onClick: () => void;
}) {
  return (
    <button className="feature-card" onClick={onClick}>
      <span className="feature-icon">{icon}</span>
      <strong>{title}</strong><span>{text}</span>
      <span className="feature-arrow"><ArrowRight size={17} /></span>
    </button>
  );
}

function InfoCard({ icon, title, text }: {
  icon: ReactNode; title: string; text: string;
}) {
  return (
    <div className="feature-card static-card">
      <span className="feature-icon">{icon}</span><strong>{title}</strong><span>{text}</span>
    </div>
  );
}

function Metric({ icon, label, value, note }: {
  icon: ReactNode; label: string; value: string; note: string;
}) {
  return (
    <div className="metric-card">
      <span className="metric-icon">{icon}</span>
      <span className="metric-label">{label}</span>
      <strong>{value}</strong><span className="metric-note">{note}</span>
    </div>
  );
}

function Info({ label, value }: { label: string; value: string }) {
  return <div className="info-item"><span>{label}</span><strong>{value}</strong></div>;
}

function Workflow({ number, title, text }: {
  number: string; title: string; text: string;
}) {
  return (
    <div className="workflow-item">
      <span className="workflow-number">{number}</span>
      <div><strong>{title}</strong><p>{text}</p></div>
    </div>
  );
}

function CardTopline({ title, tag }: { title: string; tag: string }) {
  return (
    <div className="card-topline">
      <h2>{title}</h2><span className="status-tag">{tag}</span>
    </div>
  );
}

function Notice({ text }: { text: string }) {
  return (
    <div className="notice"><ShieldCheck size={18} /><span>{text}</span></div>
  );
}
export default App;