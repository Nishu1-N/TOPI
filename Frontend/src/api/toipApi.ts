import type {
  AmesResult,
  CompoundAnalysis,
  DoseExposureAssessment,
  EndpointPrediction,
  ExposureContextInput,
  OverallRiskLevel,
  RiskLevel,
} from '../types';
import { HERO_MOLECULE_STRUCTURE } from '../data/compounds';

const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, '') ||
  'http://127.0.0.1:8000';

export interface CompoundSearchItem {
  source?: 'catalog' | 'pubchem';
  cid?: number | null;
  source_id: string;
  compound_name: string;
  iupac_name?: string | null;
  molecular_formula?: string | null;
  molecular_weight?: number | null;
  cas_number?: string | null;
  smiles: string;
  in_catalog?: boolean;
  is_exact_match?: boolean;
}

export interface CompoundIdentifyResponse {
  query: string;
  status: 'found' | 'ambiguous' | 'not_found';
  count: number;
  results: CompoundSearchItem[];
  pubchem_error?: string | null;
}

export interface CompoundSearchResponse {
  query: string;
  count: number;
  results: CompoundSearchItem[];
}

export interface BackendEndpointPrediction {
  endpoint: string;
  target_organs?: string[];
  target_organ?: string;
  organ?: string;
  model_type?: string;
  predicted_class: number | null;
  prediction: string;
  positive_class_probability_percent: number | null;
  score_valid?: boolean;
  score_is_calibrated?: boolean;
  decision_threshold_percent?: number | null;
}

export interface BackendToipResponse {
  compound_name?: string | null;
  in_catalog?: boolean;
  structure_valid?: boolean;
  ml_model_executed?: boolean;
  prediction_category?: string;
  chemical_domain_class?: string;
  applicability_domain_status?: string;
  canonical_smiles: string;
  raw_canonical_smiles?: string;
  profile_name: string;
  molecular_info?: {
    molecular_formula?: string;
    molecular_weight?: number;
    logp?: number;
    tpsa?: number;
  };
  applicability_domain?: {
    in_training_dataset: boolean;
    is_unseen_compound: boolean;
    is_uncertain?: boolean;
    is_evaluable?: boolean;
    is_inorganic_or_elemental?: boolean;
    contains_metal_or_metalloid?: boolean;
    closest_training_similarity: number | null;
    mean_top_5_similarity: number | null;
    domain_status: string;
    warning: string | null;
  };
  hazard_notices?: Array<{
    category: string;
    title: string;
    message: string;
  }>;
  endpoint_scope?: {
    covered_endpoints?: string[];
    not_covered_hazards?: string[];
  };
  predictions: Record<string, BackendEndpointPrediction>;
  organ_profile?: {
    liver?: BackendEndpointPrediction;
    heart?: BackendEndpointPrediction;
    kidney?: BackendEndpointPrediction;
    brain?: BackendEndpointPrediction;
    dna?: BackendEndpointPrediction & {
      ml_model_executed?: boolean;
      reliability?: unknown;
      interpretation_note?: string;
    };
  };
  corrosivity_prediction?: BackendEndpointPrediction & {
    ml_model_executed?: boolean;
    reliability?: {
      domain_status?: string;
      closest_training_similarity?: number | null;
      warning?: string | null;
    };
    interpretation_note?: string;
  };
  dose_exposure_assessment?: {
    is_evaluable: boolean;
    body_weight_kg: number;
    exposure_route: string;
    dose_mg_per_day: number | null;
    dose_mg_per_kg_day: number | null;
    ld50: {
      model_type: string;
      predicted_pld50: number;
      predicted_ld50_mg_kg: number;
      uncertainty_interval_mg_kg: [number, number];
      ghs_category: number | null;
      ghs_label: string;
      domain: {
        in_training_dataset: boolean;
        closest_training_similarity: number | null;
        domain_status: string;
        is_uncertain: boolean;
      };
    } | null;
    noael: {
      model_type: string;
      predicted_log10_noael: number;
      predicted_noael_mg_kg_day: number;
      uncertainty_interval_mg_kg_day: [number, number];
      estimated_screening_adi_mg_kg_day: number;
      estimated_screening_daily_limit_mg_day: number;
      domain: {
        in_training_dataset: boolean;
        closest_training_similarity: number | null;
        domain_status: string;
        is_uncertain: boolean;
      };
    } | null;
    exposure_assessment: {
      provided: boolean;
      status: string;
      margin_of_exposure_noael: number | null;
      acute_ld50_ratio: number | null;
      route_warning?: string | null;
      summary: string;
    };
    concentration_ph_assessment: {
      provided: boolean;
      concentration_percent?: number | null;
      effective_ph?: number | null;
      ph_source?: string;
      ph_note?: string;
      status: string;
      summary: string;
    };
  };
  interpretation_note?: string;
}

export interface BackendHistoryRow {
  id: number;
  compound_name?: string | null;
  smiles: string;
  canonical_smiles: string;
  endpoint: string;
  prediction: string;
  positive_probability: number | string;
  molecular_formula?: string | null;
  is_new_compound?: boolean | null;
  domain_status?: string | null;
  created_at: string | null;
}

export interface BackendHistoryResponse {
  count: number;
  history: BackendHistoryRow[];
}

const ENDPOINT_ORDER: Array<{
  backendKey: string;
  frontendId: EndpointPrediction['id'];
  label: string;
}> = [
  { backendKey: 'carcinogenicity', frontendId: 'carcinogenicity', label: 'Carcinogenicity' },
  { backendKey: 'cardiotoxicity', frontendId: 'cardiotoxicity', label: 'Cardiotoxicity' },
  { backendKey: 'developmental_toxicity', frontendId: 'developmental', label: 'Developmental Toxicity' },
  { backendKey: 'hepatotoxicity', frontendId: 'hepatotoxicity', label: 'Hepatotoxicity' },
  { backendKey: 'nephrotoxicity', frontendId: 'nephrotoxicity', label: 'Nephrotoxicity' },
  { backendKey: 'neurotoxicity', frontendId: 'neurotoxicity', label: 'Neurotoxicity' },
  { backendKey: 'reproductive_toxicity', frontendId: 'reproductive', label: 'Reproductive Toxicity' },
];

const ENDPOINT_NAME_TO_ID: Record<string, { id: EndpointPrediction['id']; label: string; isAmes?: boolean }> = {
  carcinogenicity: { id: 'carcinogenicity', label: 'Carcinogenicity' },
  cardiotoxicity: { id: 'cardiotoxicity', label: 'Cardiotoxicity' },
  'developmental toxicity': { id: 'developmental', label: 'Developmental Toxicity' },
  hepatotoxicity: { id: 'hepatotoxicity', label: 'Hepatotoxicity' },
  nephrotoxicity: { id: 'nephrotoxicity', label: 'Nephrotoxicity' },
  neurotoxicity: { id: 'neurotoxicity', label: 'Neurotoxicity' },
  'reproductive toxicity': { id: 'reproductive', label: 'Reproductive Toxicity' },
  'ames bacterial mutagenicity': { id: 'ames', label: 'Ames Mutagenicity', isAmes: true },
  'skin corrosion (ghs)': { id: 'corrosion', label: 'Skin Corrosion (GHS)' },
};

const FALLBACK_ORGAN_HEADINGS: Record<EndpointPrediction['id'], string> = {
  nephrotoxicity: 'KIDNEYS',
  hepatotoxicity: 'LIVER',
  neurotoxicity: 'BRAIN & NERVOUS SYSTEM',
  cardiotoxicity: 'HEART',
  reproductive: 'OVARIES, TESTES, UTERUS',
  developmental: 'EMBRYO & FETUS',
  carcinogenicity: 'CANCER RISK',
  ames: 'DNA',
  corrosion: 'SKIN / SURFACE CONTACT',
};

function resolveOrganHeading(
  id: EndpointPrediction['id'],
  pred?: BackendEndpointPrediction
): string {
  if (pred?.target_organs && pred.target_organs.length > 0) {
    const cleaned = pred.target_organs.map((o) => o.trim()).filter(Boolean);
    if (cleaned.length > 0) {
      const joined = cleaned.length === 2 ? cleaned.join(' & ') : cleaned.join(', ');
      return joined.toUpperCase();
    }
  }
  if (pred?.target_organ?.trim()) {
    return pred.target_organ.trim().toUpperCase();
  }
  if (pred?.organ?.trim()) {
    return pred.organ.trim().toUpperCase();
  }
  return FALLBACK_ORGAN_HEADINGS[id];
}

function toOrganRiskStatus(
  predictedClass: number | null,
  probabilityPercent: number | null,
  scoreValid: boolean
): RiskLevel {
  if (!scoreValid || predictedClass === null || probabilityPercent === null) {
    return 'Not Evaluable';
  }
  if (predictedClass === 1) {
    return probabilityPercent >= 65 ? 'High Risk' : 'Moderate Risk';
  }
  return 'Low Predicted Risk';
}

interface OverallRiskDoseContext {
  ld50MgKg?: number | null;
  ghsCategory?: number | null;
  moeNoael?: number | null;
}

function summarizeOverallRisk(
  endpoints: EndpointPrediction[],
  isUncertain = false,
  isEvaluable = true,
  hasCorrosivityOrMetalNotice = false,
  domainStatus?: string,
  doseContext?: OverallRiskDoseContext
): {
  overallLevel: OverallRiskLevel;
  overallBannerText: string;
  overallSubtext: string;
} {
  const nonEvaluableCount = endpoints.filter((ep) => !ep.scoreValid || ep.status === 'Not Evaluable').length;

  if (!isEvaluable || nonEvaluableCount === endpoints.length) {
    return {
      overallLevel: 'Out of Domain',
      overallBannerText: hasCorrosivityOrMetalNotice
        ? 'Non-Organic / Corrosive Species — Outside Organic QSAR Scope'
        : 'Non-Organic / Minimal-Atom Species — Outside Organic QSAR Scope',
      overallSubtext:
        'TOIP ML models evaluate carbon-based organic small molecules (including new compounds not in the catalog). Inorganic or minimal-atom species cannot be reliably predicted by organic QSAR models.',
    };
  }

  if (domainStatus === 'Out-of-Domain') {
    return {
      overallLevel: 'Out of Domain',
      overallBannerText: 'Experimental — Outside Applicability Domain (Unreliable)',
      overallSubtext:
        'Low structural similarity to training chemical space (< 40% Tanimoto). Individual endpoint outputs are experimental extrapolations and do not establish safety or toxicity.',
    };
  }

  const isBoundary = domainStatus === 'Boundary of Applicability Domain';
  const amesPositive = endpoints.some((ep) => ep.isAmes && ep.predictedClass === 1);
  const organPositives = endpoints.filter((ep) => !ep.isAmes && ep.predictedClass === 1);
  // In Boundary AD, only high-confidence (>=75%) endpoint scores are treated as confident alerts.
  const strongThreshold = isBoundary ? 75 : 70;
  const strongOrganAlerts = organPositives.filter(
    (ep) => (ep.percentage ?? 0) >= strongThreshold
  );
  const confidentOrganAlerts = isBoundary
    ? organPositives.filter((ep) => (ep.percentage ?? 0) >= 65)
    : organPositives;

  const hasAcuteLethalityHazard =
    doseContext?.ghsCategory != null && doseContext.ghsCategory <= 3;
  const hasNarrowMoe =
    doseContext?.moeNoael != null && doseContext.moeNoael < 10;
  const isLowAcuteToxicity =
    doseContext?.ld50MgKg != null && doseContext.ld50MgKg > 2000;

  const isHighRisk =
    (amesPositive && (organPositives.length >= 1 || hasAcuteLethalityHazard)) ||
    confidentOrganAlerts.length >= 4 ||
    strongOrganAlerts.length >= 3 ||
    hasAcuteLethalityHazard ||
    hasNarrowMoe;

  if (isHighRisk) {
    const reasons: string[] = [];
    if (amesPositive) reasons.push('Ames mutagenicity positive');
    if (confidentOrganAlerts.length > 0) {
      reasons.push(`${confidentOrganAlerts.length} organ endpoint alert${confidentOrganAlerts.length > 1 ? 's' : ''}`);
    }
    if (hasAcuteLethalityHazard) reasons.push(`GHS Category ${doseContext?.ghsCategory} acute oral LD50`);
    if (hasNarrowMoe) reasons.push('MoE < 10x NOAEL');
    return {
      overallLevel: 'High Risk',
      overallBannerText: isUncertain
        ? 'Multi-Signal Toxicity Alerts (Boundary of Domain)'
        : 'Multi-Signal Toxicity Alerts Predicted',
      overallSubtext: `Triggered by ${reasons.join(', ')}. Review individual endpoints and exposure thresholds.`,
    };
  }

  // A single borderline (<60%) organ signal with negative Ames and low acute lethality (LD50 > 2000 mg/kg)
  // should not escalate a benign molecule into Moderate/High Risk.
  const onlySingleBorderlineSignal =
    !amesPositive &&
    organPositives.length === 1 &&
    (organPositives[0].percentage ?? 0) < 60 &&
    (isLowAcuteToxicity || isBoundary);

  if (!onlySingleBorderlineSignal && (amesPositive || confidentOrganAlerts.length > 0)) {
    const alertCount = confidentOrganAlerts.length + (amesPositive ? 1 : 0);
    return {
      overallLevel: 'Moderate Risk',
      overallBannerText: isUncertain
        ? 'Targeted Endpoint Alert (Boundary / Uncertain Domain)'
        : 'Targeted Endpoint Alert Detected',
      overallSubtext: `${alertCount} of ${endpoints.length} evaluated endpoints flagged without multi-system or acute lethal escalation. Risk remains dose-dependent.`,
    };
  }

  if (isUncertain) {
    return {
      overallLevel: 'Out of Domain',
      overallBannerText: 'Uncertain — Boundary of Applicability Domain',
      overallSubtext:
        'Predictions near the applicability domain boundary without strong multi-endpoint support have limited reliability.',
    };
  }

  return {
    overallLevel: 'Low Predicted Risk',
    overallBannerText: onlySingleBorderlineSignal
      ? 'Low Overall Screening Risk (1 Borderline Signal)'
      : 'No Endpoint Alerts Predicted (Screening Only)',
    overallSubtext: onlySingleBorderlineSignal
      ? `${organPositives[0].name} showed a borderline score (${organPositives[0].percentage}%) while Ames mutagenicity and remaining endpoints were negative.`
      : 'Negative predictions apply only to these 8 models and do NOT establish overall safety or rule out acute corrosivity, irritation, or dose-dependent toxicity.',
  };
}

function formatAnalyzedAt(date: Date): { analyzedAt: string; isoDate: string } {
  const isoDate = date.toISOString().slice(0, 10);
  const analyzedAt = date.toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
  return { analyzedAt, isoDate };
}

async function parseErrorDetail(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: string };
    if (body?.detail) return body.detail;
  } catch {
    // Ignore JSON parse failures
  }
  return `Request failed with status ${response.status}`;
}

export async function searchCompounds(
  query: string,
  limit = 10
): Promise<CompoundSearchResponse> {
  const params = new URLSearchParams({
    q: query,
    limit: String(limit),
  });
  const response = await fetch(`${API_BASE_URL}/compounds/search?${params.toString()}`);
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }
  return (await response.json()) as CompoundSearchResponse;
}

export async function identifyCompounds(
  query: string,
  limit = 8
): Promise<CompoundIdentifyResponse> {
  const params = new URLSearchParams({
    q: query,
    limit: String(limit),
  });
  const response = await fetch(`${API_BASE_URL}/compounds/identify?${params.toString()}`);
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }
  return (await response.json()) as CompoundIdentifyResponse;
}

export async function predictToip(
  smiles: string,
  compoundName?: string,
  exposureContext?: ExposureContextInput
): Promise<BackendToipResponse> {
  const response = await fetch(`${API_BASE_URL}/predict/toip`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      smiles,
      compound_name: compoundName?.trim() || null,
      dose_mg_per_day: exposureContext?.doseMgPerDay ?? null,
      body_weight_kg: exposureContext?.bodyWeightKg ?? null,
      exposure_route: exposureContext?.exposureRoute ?? null,
      concentration_percent: exposureContext?.concentrationPercent ?? null,
      ph: exposureContext?.ph ?? null,
    }),
  });
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }
  return (await response.json()) as BackendToipResponse;
}

export async function fetchHistory(): Promise<BackendHistoryResponse> {
  const response = await fetch(`${API_BASE_URL}/history`);
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }
  return (await response.json()) as BackendHistoryResponse;
}

export async function clearHistory(): Promise<{ message: string; deleted_count: number }> {
  const response = await fetch(`${API_BASE_URL}/history`, {
    method: 'DELETE',
  });
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }
  return (await response.json()) as { message: string; deleted_count: number };
}

export function mapToipResponseToAnalysis(
  response: BackendToipResponse,
  compoundName?: string,
  iupacName?: string | null
): CompoundAnalysis {
  const endpoints: EndpointPrediction[] = ENDPOINT_ORDER.map(
    ({ backendKey, frontendId, label }) => {
      const pred = response.predictions[backendKey];
      const scoreValid = pred?.score_valid ?? pred?.positive_class_probability_percent !== null;
      const pct =
        scoreValid && pred?.positive_class_probability_percent !== null && pred?.positive_class_probability_percent !== undefined
          ? Math.round(Number(pred.positive_class_probability_percent) * 10) / 10
          : null;
      const predictedClass = pred?.predicted_class ?? null;
      return {
        id: frontendId,
        name: label,
        organHeading: resolveOrganHeading(frontendId, pred),
        status: toOrganRiskStatus(predictedClass, pct, Boolean(scoreValid)),
        predictedClass,
        predictionLabel: pred?.prediction || 'Not Evaluable',
        percentage: pct,
        scoreValid: Boolean(scoreValid),
        scoreIsCalibrated: pred?.score_is_calibrated ?? false,
        decisionThresholdPercent: pred?.decision_threshold_percent ?? null,
        modelType: pred?.model_type,
      };
    }
  );

  const dna = response.organ_profile?.dna;
  if (dna) {
    const scoreValid = dna.score_valid ?? dna.positive_class_probability_percent !== null;
    const pct =
      scoreValid && dna.positive_class_probability_percent !== null && dna.positive_class_probability_percent !== undefined
        ? Math.round(Number(dna.positive_class_probability_percent) * 10) / 10
        : null;
    const amesPositive =
      scoreValid && (dna.predicted_class === 1 || dna.prediction.toLowerCase().startsWith('positive'));
    const amesStatus: AmesResult = !scoreValid
      ? 'Not Evaluable'
      : amesPositive
        ? 'Positive'
        : 'Negative';
    endpoints.push({
      id: 'ames',
      name: 'Ames Mutagenicity',
      organHeading: resolveOrganHeading('ames', dna),
      status: amesStatus,
      predictedClass: scoreValid ? (amesPositive ? 1 : 0) : null,
      predictionLabel: dna.prediction,
      percentage: pct,
      scoreValid: Boolean(scoreValid),
      scoreIsCalibrated: dna.score_is_calibrated ?? false,
      decisionThresholdPercent: dna.decision_threshold_percent ?? null,
      modelType: dna.model_type,
      isAmes: true,
    });
  }

  const domain = response.applicability_domain;
  const isUncertain = Boolean(domain?.is_uncertain);
  const isEvaluable = domain?.is_evaluable ?? true;
  const hazardNotices = response.hazard_notices ?? [];
  const hasCorrosivityOrMetalNotice = hazardNotices.some(
    (n) => n.category === 'corrosivity_scope_warning' || n.category === 'metal_scope_warning'
  );

  const doseRawForSummary = response.dose_exposure_assessment;
  const { overallLevel, overallBannerText, overallSubtext } = summarizeOverallRisk(
    endpoints,
    isUncertain,
    isEvaluable,
    hasCorrosivityOrMetalNotice,
    domain?.domain_status,
    doseRawForSummary
      ? {
          ld50MgKg: doseRawForSummary.ld50?.predicted_ld50_mg_kg ?? null,
          ghsCategory: doseRawForSummary.ld50?.ghs_category ?? null,
          moeNoael: doseRawForSummary.exposure_assessment?.margin_of_exposure_noael ?? null,
        }
      : undefined
  );
  const { analyzedAt, isoDate } = formatAnalyzedAt(new Date());

  const corr = response.corrosivity_prediction;
  const corrosivityPrediction = corr
    ? (() => {
        const scoreValid = corr.score_valid ?? corr.positive_class_probability_percent !== null;
        const pct =
          scoreValid &&
          corr.positive_class_probability_percent !== null &&
          corr.positive_class_probability_percent !== undefined
            ? Math.round(Number(corr.positive_class_probability_percent) * 10) / 10
            : null;
        const predictedClass = corr.predicted_class ?? null;
        return {
          id: 'corrosion' as const,
          name: 'Skin Corrosion (GHS)',
          organHeading: resolveOrganHeading('corrosion', corr),
          status: toOrganRiskStatus(predictedClass, pct, Boolean(scoreValid)),
          predictedClass,
          predictionLabel: corr.prediction || 'Not Evaluable',
          percentage: pct,
          scoreValid: Boolean(scoreValid),
          scoreIsCalibrated: corr.score_is_calibrated ?? false,
          decisionThresholdPercent: corr.decision_threshold_percent ?? null,
          modelType: corr.model_type,
          mlModelExecuted: corr.ml_model_executed ?? Boolean(scoreValid),
          isCorrosion: true,
          domainStatus: corr.reliability?.domain_status,
          closestTrainingSimilarity: corr.reliability?.closest_training_similarity ?? null,
          warning: corr.reliability?.warning ?? null,
          interpretationNote: corr.interpretation_note,
        };
      })()
    : undefined;

  const doseRaw = response.dose_exposure_assessment;
  const doseExposureAssessment: DoseExposureAssessment | undefined = doseRaw
    ? {
        isEvaluable: doseRaw.is_evaluable,
        bodyWeightKg: doseRaw.body_weight_kg,
        exposureRoute: doseRaw.exposure_route,
        doseMgPerDay: doseRaw.dose_mg_per_day,
        doseMgPerKgDay: doseRaw.dose_mg_per_kg_day,
        ld50: doseRaw.ld50
          ? {
              modelType: doseRaw.ld50.model_type,
              predictedPld50: doseRaw.ld50.predicted_pld50,
              predictedLd50MgKg: doseRaw.ld50.predicted_ld50_mg_kg,
              uncertaintyIntervalMgKg: doseRaw.ld50.uncertainty_interval_mg_kg,
              ghsCategory: doseRaw.ld50.ghs_category,
              ghsLabel: doseRaw.ld50.ghs_label,
              domain: {
                inTrainingDataset: doseRaw.ld50.domain.in_training_dataset,
                closestTrainingSimilarity: doseRaw.ld50.domain.closest_training_similarity,
                domainStatus: doseRaw.ld50.domain.domain_status,
                isUncertain: doseRaw.ld50.domain.is_uncertain,
              },
            }
          : null,
        noael: doseRaw.noael
          ? {
              modelType: doseRaw.noael.model_type,
              predictedLog10Noael: doseRaw.noael.predicted_log10_noael,
              predictedNoaelMgKgDay: doseRaw.noael.predicted_noael_mg_kg_day,
              uncertaintyIntervalMgKgDay: doseRaw.noael.uncertainty_interval_mg_kg_day,
              estimatedScreeningAdiMgKgDay: doseRaw.noael.estimated_screening_adi_mg_kg_day,
              estimatedScreeningDailyLimitMgDay: doseRaw.noael.estimated_screening_daily_limit_mg_day,
              domain: {
                inTrainingDataset: doseRaw.noael.domain.in_training_dataset,
                closestTrainingSimilarity: doseRaw.noael.domain.closest_training_similarity,
                domainStatus: doseRaw.noael.domain.domain_status,
                isUncertain: doseRaw.noael.domain.is_uncertain,
              },
            }
          : null,
        exposureAssessment: {
          provided: doseRaw.exposure_assessment.provided,
          status: doseRaw.exposure_assessment.status,
          marginOfExposureNoael: doseRaw.exposure_assessment.margin_of_exposure_noael,
          acuteLd50Ratio: doseRaw.exposure_assessment.acute_ld50_ratio,
          routeWarning: doseRaw.exposure_assessment.route_warning,
          summary: doseRaw.exposure_assessment.summary,
        },
        concentrationPhAssessment: {
          provided: doseRaw.concentration_ph_assessment.provided,
          concentrationPercent: doseRaw.concentration_ph_assessment.concentration_percent,
          effectivePh: doseRaw.concentration_ph_assessment.effective_ph,
          phSource: doseRaw.concentration_ph_assessment.ph_source,
          phNote: doseRaw.concentration_ph_assessment.ph_note,
          status: doseRaw.concentration_ph_assessment.status,
          summary: doseRaw.concentration_ph_assessment.summary,
        },
      }
    : undefined;

  return {
    id: `toip-${Date.now()}`,
    name: compoundName?.trim() || response.compound_name?.trim() || 'New / Unnamed Compound',
    smiles: response.canonical_smiles,
    molecularFormula: response.molecular_info?.molecular_formula,
    iupacName: iupacName?.trim() || undefined,
    inCatalog: response.in_catalog,
    structureValid: response.structure_valid ?? true,
    mlModelExecuted: response.ml_model_executed ?? isEvaluable,
    predictionCategory: response.prediction_category,
    chemicalDomainClass: response.chemical_domain_class,
    corrosivityPrediction,
    doseExposureAssessment,
    applicabilityDomain: domain
      ? {
          inTrainingDataset: domain.in_training_dataset,
          isUnseenCompound: domain.is_unseen_compound,
          isUncertain: domain.is_uncertain,
          isEvaluable: domain.is_evaluable,
          isInorganicOrElemental: domain.is_inorganic_or_elemental,
          containsMetalOrMetalloid: domain.contains_metal_or_metalloid,
          closestTrainingSimilarity: domain.closest_training_similarity,
          domainStatus: domain.domain_status,
          warning: domain.warning,
        }
      : undefined,
    hazardNotices,
    endpointScope: response.endpoint_scope
      ? {
          coveredEndpoints: response.endpoint_scope.covered_endpoints ?? [],
          notCoveredHazards: response.endpoint_scope.not_covered_hazards ?? [],
        }
      : undefined,
    interpretationNote: response.interpretation_note,
    analyzedAt,
    isoDate,
    overallLevel,
    overallBannerText,
    overallSubtext,
    endpoints,
    structure: HERO_MOLECULE_STRUCTURE,
  };
}

export function mapHistoryRowsToAnalyses(rows: BackendHistoryRow[]): CompoundAnalysis[] {
  const groups = new Map<string, BackendHistoryRow[]>();

  for (const row of rows) {
    const timestampBucket = row.created_at ? row.created_at.slice(0, 19) : 'unknown';
    const smilesKey = row.canonical_smiles || row.smiles;
    const key = `${smilesKey}__${timestampBucket}`;
    const existing = groups.get(key);
    if (existing) {
      existing.push(row);
    } else {
      groups.set(key, [row]);
    }
  }

  const analyses: CompoundAnalysis[] = [];

  for (const [key, groupRows] of groups.entries()) {
    const first = groupRows[0];
    const parsedDate = first.created_at ? new Date(first.created_at) : new Date();
    const { analyzedAt, isoDate } = formatAnalyzedAt(
      Number.isNaN(parsedDate.getTime()) ? new Date() : parsedDate
    );

    const endpoints: EndpointPrediction[] = [];
    const seenIds = new Set<string>();
    let corrosivityPrediction: CompoundAnalysis['corrosivityPrediction'];

    for (const row of groupRows) {
      const meta = ENDPOINT_NAME_TO_ID[row.endpoint.trim().toLowerCase()];
      if (!meta || seenIds.has(meta.id)) continue;
      seenIds.add(meta.id);

      const predLower = row.prediction.trim().toLowerCase();
      const notEvaluable = predLower.startsWith('not evaluable') || predLower.startsWith('outside domain');
      const isPositive = !notEvaluable && predLower.startsWith('positive');
      const pct = notEvaluable ? null : Math.round(Number(row.positive_probability ?? 0) * 10) / 10;

      if (meta.id === 'corrosion') {
        const predictedClass = notEvaluable ? null : isPositive ? 1 : 0;
        corrosivityPrediction = {
          id: 'corrosion',
          name: meta.label,
          organHeading: resolveOrganHeading(meta.id),
          status: toOrganRiskStatus(predictedClass, pct, !notEvaluable),
          predictedClass,
          predictionLabel: row.prediction,
          percentage: pct,
          scoreValid: !notEvaluable,
          isCorrosion: true,
          domainStatus: row.domain_status ?? undefined,
        };
      } else if (meta.isAmes) {
        endpoints.push({
          id: meta.id,
          name: meta.label,
          organHeading: resolveOrganHeading(meta.id),
          status: notEvaluable ? 'Not Evaluable' : isPositive ? 'Positive' : 'Negative',
          predictedClass: notEvaluable ? null : isPositive ? 1 : 0,
          predictionLabel: row.prediction,
          percentage: pct,
          scoreValid: !notEvaluable,
          isAmes: true,
        });
      } else {
        const predictedClass = notEvaluable ? null : isPositive ? 1 : 0;
        endpoints.push({
          id: meta.id,
          name: meta.label,
          organHeading: resolveOrganHeading(meta.id),
          status: toOrganRiskStatus(predictedClass, pct, !notEvaluable),
          predictedClass,
          predictionLabel: row.prediction,
          percentage: pct,
          scoreValid: !notEvaluable,
        });
      }
    }

    // Prefer the 7 core TOIP organ rows for the profile-level domain_status, since
    // Ames and Skin Corrosion (GHS) have their own independent training-set domains.
    const primaryRow =
      groupRows.find((r) => {
        const ep = r.endpoint.trim().toLowerCase();
        return ep !== 'ames bacterial mutagenicity' && ep !== 'skin corrosion (ghs)';
      }) || first;

    const profileDomainStatus = primaryRow.domain_status;
    const isHistoryUncertain =
      profileDomainStatus === 'Out-of-Domain' ||
      profileDomainStatus === 'Out-of-Domain (Extrapolation)' ||
      profileDomainStatus === 'Boundary of Applicability Domain';
    const isHistoryEvaluable = !endpoints.every((ep) => !ep.scoreValid);

    const { overallLevel, overallBannerText, overallSubtext } = summarizeOverallRisk(
      endpoints,
      isHistoryUncertain,
      isHistoryEvaluable,
      false,
      profileDomainStatus ?? undefined
    );

    analyses.push({
      id: `hist-${first.id}-${key}`,
      name: first.compound_name?.trim() || 'Chemical Name Not Identified',
      smiles: first.canonical_smiles || first.smiles,
      molecularFormula: first.molecular_formula || undefined,
      applicabilityDomain: profileDomainStatus
        ? {
            inTrainingDataset: !(primaryRow.is_new_compound ?? false),
            isUnseenCompound: Boolean(primaryRow.is_new_compound),
            isUncertain: isHistoryUncertain,
            isEvaluable: isHistoryEvaluable,
            closestTrainingSimilarity: null,
            domainStatus: profileDomainStatus,
            warning: isHistoryUncertain
              ? "Prediction generated outside or near the boundary of the model's applicability domain. Reliability may be limited."
              : null,
          }
        : undefined,
      analyzedAt,
      isoDate,
      overallLevel,
      overallBannerText,
      overallSubtext,
      endpoints,
      corrosivityPrediction,
      structure: HERO_MOLECULE_STRUCTURE,
    });
  }

  return analyses;
}
