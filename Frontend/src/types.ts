export type PageId = 'dashboard' | 'new-analysis' | 'results' | 'history' | 'about';

export type RiskLevel =
  | 'High Risk'
  | 'Moderate Risk'
  | 'Low Predicted Risk'
  | 'Not Evaluable';

export type OverallRiskLevel =
  | 'High Risk'
  | 'Moderate Risk'
  | 'Low Predicted Risk'
  | 'Out of Domain';

export type AmesResult = 'Negative' | 'Positive' | 'Not Evaluable';

export interface EndpointPrediction {
  id:
    | 'carcinogenicity'
    | 'cardiotoxicity'
    | 'developmental'
    | 'hepatotoxicity'
    | 'nephrotoxicity'
    | 'neurotoxicity'
    | 'reproductive'
    | 'ames'
    | 'corrosion';
  name: string;
  organHeading?: string;
  status: RiskLevel | AmesResult;
  predictedClass: number | null;
  predictionLabel: string;
  percentage: number | null;
  scoreValid: boolean;
  scoreIsCalibrated?: boolean;
  decisionThresholdPercent?: number | null;
  modelType?: string;
  mlModelExecuted?: boolean;
  isAmes?: boolean;
  isCorrosion?: boolean;
}

export interface Atom3D {
  id: number;
  element: 'C' | 'O' | 'N' | 'H' | 'S' | 'Cl' | 'F';
  x: number;
  y: number;
  z: number;
}

export interface Bond3D {
  from: number;
  to: number;
  order?: 1 | 2;
}

export interface MoleculeStructure {
  atoms: Atom3D[];
  bonds: Bond3D[];
}

export interface ApplicabilityDomainInfo {
  inTrainingDataset: boolean;
  isUnseenCompound: boolean;
  isUncertain?: boolean;
  isEvaluable?: boolean;
  isInorganicOrElemental?: boolean;
  containsMetalOrMetalloid?: boolean;
  closestTrainingSimilarity: number | null;
  domainStatus: string;
  warning: string | null;
}

export interface HazardNotice {
  category: string;
  title: string;
  message: string;
}

export interface EndpointScopeInfo {
  coveredEndpoints: string[];
  notCoveredHazards: string[];
}

export interface ExposureContextInput {
  doseMgPerDay?: number | null;
  bodyWeightKg?: number | null;
  exposureRoute?: 'oral' | 'dermal' | 'inhalation' | null;
  concentrationPercent?: number | null;
  ph?: number | null;
}

export interface DoseDomainInfo {
  inTrainingDataset: boolean;
  closestTrainingSimilarity: number | null;
  domainStatus: string;
  isUncertain: boolean;
}

export interface DoseExposureAssessment {
  isEvaluable: boolean;
  bodyWeightKg: number;
  exposureRoute: string;
  doseMgPerDay: number | null;
  doseMgPerKgDay: number | null;
  ld50: {
    modelType: string;
    predictedPld50: number;
    predictedLd50MgKg: number;
    uncertaintyIntervalMgKg: [number, number];
    ghsCategory: number | null;
    ghsLabel: string;
    domain: DoseDomainInfo;
  } | null;
  noael: {
    modelType: string;
    predictedLog10Noael: number;
    predictedNoaelMgKgDay: number;
    uncertaintyIntervalMgKgDay: [number, number];
    estimatedScreeningAdiMgKgDay: number;
    estimatedScreeningDailyLimitMgDay: number;
    domain: DoseDomainInfo;
  } | null;
  exposureAssessment: {
    provided: boolean;
    status: string;
    marginOfExposureNoael: number | null;
    acuteLd50Ratio: number | null;
    routeWarning?: string | null;
    summary: string;
  };
  concentrationPhAssessment: {
    provided: boolean;
    concentrationPercent?: number | null;
    effectivePh?: number | null;
    phSource?: string;
    phNote?: string;
    status: string;
    summary: string;
  };
}

export interface CompoundAnalysis {
  id: string;
  name: string;
  smiles: string;
  molecularFormula?: string;
  iupacName?: string;
  inCatalog?: boolean;
  structureValid?: boolean;
  mlModelExecuted?: boolean;
  predictionCategory?: string;
  chemicalDomainClass?: string;
  applicabilityDomain?: ApplicabilityDomainInfo;
  corrosivityPrediction?: EndpointPrediction & {
    domainStatus?: string;
    closestTrainingSimilarity?: number | null;
    warning?: string | null;
    interpretationNote?: string;
  };
  doseExposureAssessment?: DoseExposureAssessment;
  hazardNotices?: HazardNotice[];
  endpointScope?: EndpointScopeInfo;
  interpretationNote?: string;
  analyzedAt: string;
  isoDate: string;
  overallLevel: OverallRiskLevel;
  overallBannerText: string;
  overallSubtext?: string;
  endpoints: EndpointPrediction[];
  structure: MoleculeStructure;
}
