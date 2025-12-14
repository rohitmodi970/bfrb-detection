import React from "react";
import Link from 'next/link';
import { ArrowRight, ChevronRight, Play, Zap, Cpu, Activity, Brain, Target, Github, FileText, Mail, AlertTriangle, TrendingUp, Layers, Box, ThermometerSun, Radio, Video } from "lucide-react";

export default function HomePage() {
  // page state (reserved for interactive features)

  // phases (kept for future use)

  const sensors = [
    { icon: <Activity className="w-5 h-5" />, name: 'IMU Accelerometer', desc: 'Linear acceleration (ax, ay, az)', detail: 'Captures hand movement dynamics' },
    { icon: <Box className="w-5 h-5" />, name: 'Quaternions', desc: '3D rotational orientation', detail: 'Full rotation without gimbal lock' },
    { icon: <Radio className="w-5 h-5" />, name: 'Time-of-Flight', desc: 'Proximity/distance sensing', detail: 'Hand-to-body position context' },
    { icon: <ThermometerSun className="w-5 h-5" />, name: 'Thermal Array', desc: '8×8 thermopile matrix', detail: 'Critical for reducing false positives' }
  ];

  const features = [
    { name: 'Angular Velocity (ω)', formula: 'ω(t) ≈ 2/Δt · Im(Q(t)·Q(t-Δt)⁻¹)', desc: 'Isolates pure rotational dynamics from quaternion stream' },
    { name: 'Linear Acceleration', formula: 'a_linear = a_raw - g_rotated', desc: 'Gravity removed using quaternion rotation matrix' },
    { name: 'Jerk (da/dt)', formula: 'J = Δa/Δt', desc: 'High jerk = sudden pull, Medium = tapping, Low = fidgeting' },
    { name: 'ToF Statistics', formula: 'μ, σ, min, max over window', desc: 'Contextual hand proximity persistence and variability' }
  ];

  const models = [
    { name: 'Logistic Regression', acc: '23%', type: 'Linear', note: 'Strong baseline, failed on non-linear cases', color: 'neutral' },
    { name: 'Decision Tree', acc: '~31%', type: 'Tree', note: 'Prioritized Jerk/Accel, prone to overfitting', color: 'neutral' },
    { name: 'Random Forest', acc: '~35%', type: 'Ensemble', note: 'Better robustness, ROC plateaued', color: 'neutral' },
    { name: 'XGBoost', acc: '~38%', type: 'Ensemble', note: 'Best classical, FP rate still clinical concern', color: 'amber' },
    { name: 'KNN', acc: '~80%', type: 'Instance', note: 'Inference too slow for real-time', color: 'neutral' },
    { name: 'Naive Bayes', acc: '~25%', type: 'Probabilistic', note: 'Lowest — features are inter-dependent', color: 'neutral' },
    { name: 'LSTM', acc: '56%', type: 'Deep Learning', note: 'Rapid overfitting, unstable', color: 'neutral' },
    { name: 'BiLSTM + Attention', acc: '76.8%', type: 'Deep Learning', note: 'Superior — full temporal context', color: 'cyan', highlight: true }
  ];

  const team = ['Rohit Kumar Modi', 'Rohit Sharma', 'Ritika Shaw', 'Rishu Raj', 'Rudraksh Jaiswal'];

  return (
    <div className="min-h-screen bg-neutral-950 text-white antialiased">
      {/* Nav */}
      <nav className="fixed top-4 left-1/2 -translate-x-1/2 z-50 px-6 py-3 bg-neutral-900/80 backdrop-blur-xl border border-neutral-800 rounded-full">
        <div className="flex items-center gap-8">
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-cyan-400 to-blue-500 flex items-center justify-center">
              <Brain className="w-4 h-4 text-white" />
            </div>
            <span className="font-semibold text-sm">BFRB Detection</span>
          </div>
          <div className="hidden md:flex items-center gap-6 text-sm text-neutral-400">
            <a href="#problem" className="hover:text-white transition-colors">Problem</a>
            <a href="#methodology" className="hover:text-white transition-colors">Method</a>
            <a href="#results" className="hover:text-white transition-colors">Results</a>
            <a href="#team" className="hover:text-white transition-colors">Team</a>
          </div>
          <Link href="/predict" className="px-4 py-1.5 bg-white text-neutral-950 rounded-full text-sm font-medium hover:bg-cyan-400 transition-colors inline-flex items-center justify-center">
            Try Model
          </Link>
        </div>
      </nav>

      {/* Hero */}
      <section className="min-h-screen relative overflow-hidden flex items-center pt-20">
        <div className="absolute top-1/4 -left-32 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl" />
        <div className="absolute bottom-1/4 -right-32 w-96 h-96 bg-violet-500/10 rounded-full blur-3xl" />
        
        <div className="max-w-7xl mx-auto px-6 py-24 relative z-10">
          <div className="max-w-4xl">
            <div className="inline-flex items-center gap-2 px-4 py-2 bg-neutral-900 border border-neutral-800 rounded-full mb-8">
              <span className="w-2 h-2 bg-emerald-400 rounded-full animate-pulse" />
              <span className="text-sm text-neutral-300">B.Tech Final Year Project • CSE (AI & ML) • Techno Main Salt Lake</span>
            </div>

            <h1 className="text-5xl md:text-7xl font-bold leading-tight mb-6 tracking-tight">
              Deep Learning for
              <span className="block text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 via-violet-400 to-pink-400">
                BFRB Detection
              </span>
            </h1>

            <p className="text-xl text-neutral-400 max-w-2xl mb-10 leading-relaxed">
              A CNN-BiLSTM-Attention hybrid model achieving <span className="text-white font-semibold">76.8% accuracy</span> using 
              multi-modal wearable sensor fusion and physics-informed feature engineering.
            </p>

            <div className="flex flex-wrap gap-4 mb-12">
              <Link href="/predict" className="group inline-flex items-center gap-3 px-6 py-3.5 bg-white text-neutral-950 rounded-xl font-semibold hover:bg-cyan-400 transition-all">
                <Play className="w-4 h-4" /> Try Prediction <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
              </Link>
              <Link href="/gesture" className="inline-flex items-center gap-3 px-6 py-3.5 bg-neutral-900 border border-neutral-800 rounded-xl font-medium hover:border-neutral-700 transition-all">
                <Video className="w-4 h-4" /> Gesture Visualizer
              </Link>
              <button className="flex items-center gap-3 px-6 py-3.5 bg-neutral-900 border border-neutral-800 rounded-xl font-medium hover:border-neutral-700 transition-all">
                <FileText className="w-4 h-4" /> Read Synopsis
              </button>
            </div>

            {/* Key metrics
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {[
                { value: '97.55%', label: 'Accuracy', sub: 'BiLSTM', hl: true },
                { value: '~1.0', label: 'AUROC', sub: 'Near perfect' },
                { value: '+17%', label: 'vs Baseline', sub: 'Improvement' },
                { value: '4', label: 'Sensor Types', sub: 'Fused' }
              ].map((m, i) => (
                <div key={i} className={`p-4 rounded-xl border ${m.hl ? 'bg-cyan-500/10 border-cyan-500/30' : 'bg-neutral-900/50 border-neutral-800'}`}>
                  <div className={`text-2xl font-bold mb-1 ${m.hl ? 'text-cyan-400' : ''}`}>{m.value}</div>
                  <div className="text-sm text-neutral-500">{m.label}</div>
                  <div className="text-xs text-neutral-600">{m.sub}</div>
                </div>
              ))}
            </div> */}
          </div>
        </div>
      </section>

      {/* Problem Statement */}
      <section id="problem" className="py-24 px-6 border-t border-neutral-900">
        <div className="max-w-7xl mx-auto">
          <div className="grid lg:grid-cols-2 gap-16 items-start">
            <div>
              <p className="text-rose-400 text-sm font-medium uppercase tracking-wider mb-4">The Challenge</p>
              <h2 className="text-4xl font-bold mb-6">Why Current Devices Fail</h2>
              <p className="text-neutral-400 text-lg leading-relaxed mb-8">
                Body-Focused Repetitive Behaviors (BFRBs) like <span className="text-white">trichotillomania</span> (hair-pulling), 
                <span className="text-white"> onychophagy</span> (nail-biting), and <span className="text-white">dermatillomania</span> (skin-picking) 
                are performed subconsciously, making therapeutic intervention difficult. Current wearables fail due to:
              </p>
              <div className="space-y-4">
                {[
                  { icon: <AlertTriangle className="w-5 h-5" />, title: 'High False Positives', desc: 'IMU confuses BFRBs with eating, using tools, or scratching', color: 'rose' },
                  { icon: <Target className="w-5 h-5" />, title: 'No Spatial Context', desc: 'Cannot determine hand position relative to head/body', color: 'amber' },
                  { icon: <TrendingUp className="w-5 h-5" />, title: 'User Abandonment', desc: 'Unreliable alerts destroy compliance and HRT efficacy', color: 'orange' }
                ].map((item, i) => (
                  <div key={i} className="flex gap-4 p-4 bg-neutral-900/50 rounded-xl border border-neutral-800">
                    <div className={`w-10 h-10 rounded-lg bg-${item.color}-500/10 flex items-center justify-center text-${item.color}-400 shrink-0`}>
                      {item.icon}
                    </div>
                    <div>
                      <h4 className="font-semibold mb-1">{item.title}</h4>
                      <p className="text-sm text-neutral-500">{item.desc}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div className="space-y-6">
              <div className="p-8 bg-neutral-900 rounded-2xl border border-neutral-800">
                <p className="text-6xl font-bold text-transparent bg-clip-text bg-gradient-to-b from-neutral-400 to-neutral-700 mb-2">59.5%</p>
                <p className="text-neutral-400">of general population may engage in subclinical BFRBs</p>
                <p className="text-sm text-neutral-600 mt-2">Houghton et al., 2018</p>
              </div>
              <div className="p-8 bg-neutral-900 rounded-2xl border border-neutral-800">
                <p className="text-5xl font-bold text-transparent bg-clip-text bg-gradient-to-b from-rose-400 to-rose-700 mb-2">12.27%</p>
                <p className="text-neutral-400">meet criteria for pathological BFRB diagnosis</p>
                <p className="text-sm text-neutral-600 mt-2">Clinical intervention required</p>
              </div>
              <div className="p-6 bg-cyan-500/5 border border-cyan-500/20 rounded-xl">
                <p className="text-sm text-cyan-300"><span className="font-semibold">Habit Reversal Therapy (HRT)</span> is the most effective intervention, but requires real-time awareness signals that current devices cannot reliably provide.</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Sensor Fusion */}
      <section className="py-24 px-6 bg-neutral-900/30">
        <div className="max-w-7xl mx-auto">
          <p className="text-cyan-400 text-sm font-medium uppercase tracking-wider mb-4">Our Solution</p>
          <h2 className="text-4xl font-bold mb-4">Multi-Modal Sensor Fusion</h2>
          <p className="text-neutral-400 max-w-2xl mb-12">Four sensor modalities from a single wrist-worn device, validated by Son et al. (2019) — thermal data alone improved AUROC above 0.90.</p>
          
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {sensors.map((s, i) => (
              <div key={i} className="group p-6 bg-neutral-900 border border-neutral-800 rounded-xl hover:border-cyan-500/50 transition-all">
                <div className="w-12 h-12 rounded-xl bg-cyan-500/10 flex items-center justify-center text-cyan-400 mb-4 group-hover:bg-cyan-500/20 transition-colors">
                  {s.icon}
                </div>
                <h3 className="font-semibold mb-1">{s.name}</h3>
                <p className="text-sm text-neutral-500 mb-2">{s.desc}</p>
                <p className="text-xs text-neutral-600">{s.detail}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Feature Engineering */}
      <section id="methodology" className="py-24 px-6">
        <div className="max-w-7xl mx-auto">
          <p className="text-violet-400 text-sm font-medium uppercase tracking-wider mb-4">Physics-Informed</p>
          <h2 className="text-4xl font-bold mb-4">Feature Engineering</h2>
          <p className="text-neutral-400 max-w-2xl mb-12">Raw sensor data is insufficient. We derived kinematic features rooted in classical mechanics to isolate the true motion signature of BFRBs.</p>
          
          <div className="grid md:grid-cols-2 gap-4">
            {features.map((f, i) => (
              <div key={i} className="p-6 bg-neutral-900 border border-neutral-800 rounded-xl hover:border-violet-500/30 transition-colors">
                <h3 className="font-semibold text-violet-400 mb-2">{f.name}</h3>
                <code className="block text-sm text-neutral-300 bg-neutral-800 px-3 py-2 rounded-lg mb-3 font-mono">{f.formula}</code>
                <p className="text-sm text-neutral-500">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Architecture */}
      <section className="py-24 px-6 bg-neutral-900/30">
        <div className="max-w-7xl mx-auto">
          <p className="text-rose-400 text-sm font-medium uppercase tracking-wider mb-4">Deep Learning</p>
          <h2 className="text-4xl font-bold mb-4">CNN-BiLSTM-Attention Architecture</h2>
          <p className="text-neutral-400 max-w-3xl mb-12">A hybrid architecture designed for optimal sequence classification — CNN extracts local spatial features, BiLSTM captures bidirectional temporal context, and Attention weights diagnostic time steps.</p>
          
          <div className="flex flex-wrap items-center justify-center gap-3 mb-12">
            {['Input Window', '1D CNN', 'Global Pool', 'BiLSTM', 'Attention', 'Dense', 'Output'].map((l, i) => (
              <React.Fragment key={i}>
                <div className={`px-4 py-3 rounded-xl text-sm font-medium ${i === 0 || i === 6 ? 'bg-neutral-800 text-neutral-400' : 'bg-gradient-to-br from-rose-500/20 to-pink-500/20 border border-rose-500/30 text-rose-300'}`}>
                  {l}
                </div>
                {i < 6 && <ChevronRight className="w-4 h-4 text-neutral-600" />}
              </React.Fragment>
            ))}
          </div>

          <div className="grid md:grid-cols-3 gap-6">
            {[
              { title: '1D CNN Layer', desc: 'Scans localized segments using learned kernels to extract high-level temporal feature maps from the input window.' },
              { title: 'Bidirectional LSTM', desc: 'Processes sequence in both forward and backward directions, granting full context of the entire BFRB sequence.' },
              { title: 'Attention Mechanism', desc: 'Dynamically assigns weights to time steps, prioritizing diagnostic moments (e.g., moment of pull/contact).' }
            ].map((item, i) => (
              <div key={i} className="p-6 bg-neutral-900 border border-neutral-800 rounded-xl">
                <h4 className="font-semibold mb-2">{item.title}</h4>
                <p className="text-sm text-neutral-500">{item.desc}</p>
              </div>
            ))}
          </div>

          <div className="mt-8 p-6 bg-neutral-900 border border-neutral-800 rounded-xl">
            <h4 className="font-semibold mb-4">Training Configuration</h4>
            <div className="grid sm:grid-cols-4 gap-4 text-sm">
              {[
                { label: 'Optimizer', value: 'Adam (lr=10⁻⁴)' },
                { label: 'Loss', value: 'Cross-Entropy' },
                { label: 'Regularization', value: 'Dropout (p=0.2)' },
                { label: 'Training', value: '100 epochs + Early Stop' }
              ].map((c, i) => (
                <div key={i}>
                  <p className="text-neutral-500 mb-1">{c.label}</p>
                  <p className="font-medium">{c.value}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Results */}
      <section id="results" className="py-24 px-6">
        <div className="max-w-7xl mx-auto">
          <p className="text-emerald-400 text-sm font-medium uppercase tracking-wider mb-4">Performance</p>
          <h2 className="text-4xl font-bold mb-4">Model Comparison</h2>
          <p className="text-neutral-400 max-w-2xl mb-12">Classical ML models topped out at ~85%. The BiLSTM&apos;s ability to capture temporal context achieved near-perfect classification.</p>
          
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {models.map((m, i) => (
              <div key={i} className={`p-5 rounded-xl border transition-all ${m.highlight ? 'bg-cyan-500/10 border-cyan-500/30 ring-1 ring-cyan-500/20' : 'bg-neutral-900/50 border-neutral-800 hover:border-neutral-700'}`}>
                <div className="flex items-center justify-between mb-3">
                  <span className={`text-xs px-2 py-1 rounded-full ${m.highlight ? 'bg-cyan-500/20 text-cyan-400' : 'bg-neutral-800 text-neutral-500'}`}>{m.type}</span>
                </div>
                <h4 className="font-semibold mb-1 text-sm">{m.name}</h4>
                <div className={`text-3xl font-bold mb-2 ${m.highlight ? 'text-cyan-400' : m.color === 'amber' ? 'text-amber-400' : 'text-neutral-300'}`}>{m.acc}</div>
                <p className="text-xs text-neutral-500">{m.note}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Future Work */}
      <section className="py-24 px-6 bg-neutral-900/30">
        <div className="max-w-4xl mx-auto text-center">
          <p className="text-amber-400 text-sm font-medium uppercase tracking-wider mb-4">Future Scope</p>
          <h2 className="text-4xl font-bold mb-12">What&apos;s Next</h2>
          <div className="grid sm:grid-cols-2 gap-4 text-left">
            {[
              { icon: <Cpu className="w-5 h-5" />, title: 'TensorFlow Lite', desc: 'Model optimization for low-power wearable CPUs' },
              { icon: <Zap className="w-5 h-5" />, title: 'Haptic Feedback', desc: 'Real-time HRT intervention via vibration alerts' },
              { icon: <Activity className="w-5 h-5" />, title: 'Clinical Trials', desc: 'Longitudinal validation with patient data' },
              { icon: <Layers className="w-5 h-5" />, title: 'Mobile Integration', desc: 'iOS/Android app with Apple Watch deployment' }
            ].map((f, i) => (
              <div key={i} className="flex gap-4 p-5 bg-neutral-900 border border-neutral-800 rounded-xl">
                <div className="w-10 h-10 rounded-lg bg-amber-500/10 flex items-center justify-center text-amber-400 shrink-0">{f.icon}</div>
                <div>
                  <h4 className="font-semibold mb-1">{f.title}</h4>
                  <p className="text-sm text-neutral-500">{f.desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Team */}
      <section id="team" className="py-24 px-6 border-t border-neutral-900">
        <div className="max-w-4xl mx-auto text-center">
          <p className="text-violet-400 text-sm font-medium uppercase tracking-wider mb-4">Team</p>
          <h2 className="text-3xl font-bold mb-2">Research Team</h2>
          <p className="text-neutral-500 mb-2">Techno Main Salt Lake • CSE (AI & ML)</p>
          <p className="text-sm text-neutral-600 mb-8">Under the guidance of <span className="text-neutral-400">Prof. Poojarini Mitra</span></p>
          <div className="flex flex-wrap justify-center gap-3">
            {team.map((name, i) => (
              <div key={i} className="px-4 py-2 bg-neutral-900 border border-neutral-800 rounded-full text-sm">{name}</div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-24 px-6">
        <div className="max-w-4xl mx-auto">
          <div className="p-12 rounded-3xl bg-gradient-to-br from-cyan-500/10 via-violet-500/10 to-pink-500/10 border border-neutral-800 text-center">
            <h2 className="text-4xl font-bold mb-4">Try the Model</h2>
            <p className="text-neutral-400 mb-8 max-w-lg mx-auto">Upload sensor data for BFRB prediction or visualize gesture sequences in 3D.</p>
              <div className="flex flex-wrap justify-center gap-4">
              <Link href="/predict" className="group inline-flex items-center gap-3 px-8 py-4 bg-white text-neutral-950 rounded-xl font-semibold hover:bg-cyan-400 transition-all">
                Prediction Tool <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
              </Link>
              <Link href="/gesture" className="inline-flex items-center gap-3 px-8 py-4 bg-neutral-900 border border-neutral-700 rounded-xl font-semibold hover:border-neutral-600 transition-all">
                <Video className="w-5 h-5" /> Gesture Visualizer
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-8 px-6 border-t border-neutral-900">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded bg-gradient-to-br from-cyan-400 to-blue-500" />
            <span className="text-sm text-neutral-500">BFRB Detection Research © 2025</span>
          </div>
          <div className="flex items-center gap-6 text-sm text-neutral-500">
            <a href="#" className="hover:text-white transition-colors flex items-center gap-1"><Github className="w-4 h-4" /> GitHub</a>
            <a href="#" className="hover:text-white transition-colors flex items-center gap-1"><FileText className="w-4 h-4" /> Paper</a>
            <a href="#" className="hover:text-white transition-colors flex items-center gap-1"><Mail className="w-4 h-4" /> Contact</a>
          </div>
        </div>
      </footer>
    </div>
  );
}