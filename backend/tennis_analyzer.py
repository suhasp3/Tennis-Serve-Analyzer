import cv2
import csv
import math
import numpy as np
import mediapipe as mp
import pandas as pd
from typing import Dict, List, Any, Tuple
from pathlib import Path
import json

class TennisServeAnalyzer:
    def __init__(self):
        self.mp_pose = mp.solutions.pose
        self.mp_drawing = mp.solutions.drawing_utils
        
    def angle_3pt(self, a: Tuple[float, float, float], 
                  b: Tuple[float, float, float], 
                  c: Tuple[float, float, float]) -> float:
        """Calculate angle at point b formed by points a, b, c"""
        ax, ay, az = a
        bx, by, bz = b
        cx, cy, cz = c
        
        v1 = np.array([ax-bx, ay-by, az-bz])
        v2 = np.array([cx-bx, cy-by, cz-bz])
        
        n1 = np.linalg.norm(v1)
        n2 = np.linalg.norm(v2)
        
        if n1 == 0 or n2 == 0:
            return float("nan")
            
        cosang = np.dot(v1, v2) / (n1 * n2)
        cosang = np.clip(cosang, -1.0, 1.0)
        return float(np.degrees(np.arccos(cosang)))
    
    def ema(self, prev: float, x: float, alpha: float = 0.25) -> float:
        """Exponential moving average for smoothing"""
        if np.isnan(x):
            return prev
        if prev is None or np.isnan(prev):
            return x
        return alpha * x + (1 - alpha) * prev
    
    def analyze_video(self, video_path: str) -> Dict[str, Any]:
        """Analyze tennis serve video and extract key metrics"""
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        
        times, knees, elbows, seps, wrist_y = [], [], [], [], []
        
        with self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=2,
            enable_segmentation=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        ) as pose:
            
            ema_knee = ema_elbow = ema_sep = None
            frame_idx = 0
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                    
                time_s = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = pose.process(rgb)
                
                # Calculate angles if pose detected
                rknee = relbow = sep = float("nan")
                
                if results.pose_world_landmarks:
                    landmarks = results.pose_world_landmarks.landmark
                    
                    # Right knee angle (hip-knee-ankle)
                    R_HIP = self.mp_pose.PoseLandmark.RIGHT_HIP.value
                    R_KNEE = self.mp_pose.PoseLandmark.RIGHT_KNEE.value
                    R_ANKLE = self.mp_pose.PoseLandmark.RIGHT_ANKLE.value
                    R_SHOULDER = self.mp_pose.PoseLandmark.RIGHT_SHOULDER.value
                    R_ELBOW = self.mp_pose.PoseLandmark.RIGHT_ELBOW.value
                    R_WRIST = self.mp_pose.PoseLandmark.RIGHT_WRIST.value
                    L_SHOULDER = self.mp_pose.PoseLandmark.LEFT_SHOULDER.value
                    L_HIP = self.mp_pose.PoseLandmark.LEFT_HIP.value
                    
                    # Knee flexion
                    rknee = self.angle_3pt(
                        (landmarks[R_HIP].x, landmarks[R_HIP].y, landmarks[R_HIP].z),
                        (landmarks[R_KNEE].x, landmarks[R_KNEE].y, landmarks[R_KNEE].z),
                        (landmarks[R_ANKLE].x, landmarks[R_ANKLE].y, landmarks[R_ANKLE].z)
                    )
                    
                    # Elbow extension
                    relbow = self.angle_3pt(
                        (landmarks[R_SHOULDER].x, landmarks[R_SHOULDER].y, landmarks[R_SHOULDER].z),
                        (landmarks[R_ELBOW].x, landmarks[R_ELBOW].y, landmarks[R_ELBOW].z),
                        (landmarks[R_WRIST].x, landmarks[R_WRIST].y, landmarks[R_WRIST].z)
                    )
                    
                    # Hip-shoulder separation
                    shoulder_vec = np.array([
                        landmarks[R_SHOULDER].x - landmarks[L_SHOULDER].x,
                        0.0,
                        landmarks[R_SHOULDER].z - landmarks[L_SHOULDER].z
                    ])
                    hip_vec = np.array([
                        landmarks[R_HIP].x - landmarks[L_HIP].x,
                        0.0,
                        landmarks[R_HIP].z - landmarks[L_HIP].z
                    ])
                    
                    def angle_between(u, v):
                        nu, nv = np.linalg.norm(u), np.linalg.norm(v)
                        if nu == 0 or nv == 0:
                            return float("nan")
                        c = np.dot(u, v) / (nu * nv)
                        return float(np.degrees(np.arccos(np.clip(c, -1, 1))))
                    
                    sep = angle_between(shoulder_vec, hip_vec)
                    
                    # Track wrist height for contact detection
                    wrist_y.append(landmarks[R_WRIST].y)
                else:
                    wrist_y.append(float("nan"))
                
                # Apply smoothing
                ema_knee = self.ema(ema_knee, rknee)
                ema_elbow = self.ema(ema_elbow, relbow)
                ema_sep = self.ema(ema_sep, sep)
                
                # Store data
                times.append(time_s)
                knees.append(ema_knee)
                elbows.append(ema_elbow)
                seps.append(ema_sep)
                
                frame_idx += 1
        
        cap.release()
        
        # Convert to numpy arrays for analysis
        T = np.array(times)
        K = np.array(knees)
        E = np.array(elbows)
        S = np.array(seps)
        WY = np.array(wrist_y)
        
        # Find key events
        key_events = self._find_key_events(T, K, E, S, WY)
        
        # Calculate serve phases
        phases = self._calculate_serve_phases(T, K, E, S, key_events)
        
        # Calculate metrics
        metrics = self._calculate_metrics(K, E, S, T, key_events)
        
        return {
            "timestamps": times,
            "knee_angles": knees,
            "elbow_angles": elbows,
            "hip_shoulder_sep": seps,
            "wrist_height": wrist_y.tolist(),
            "key_events": key_events,
            "phases": phases,
            "metrics": metrics,
            "duration": T[-1] if len(T) > 0 else 0
        }
    
    def _find_key_events(self, T: np.ndarray, K: np.ndarray, E: np.ndarray, 
                        S: np.ndarray, WY: np.ndarray) -> Dict[str, float]:
        """Find key timing events in the serve"""
        events = {}
        
        # 1. Deepest knee bend (minimum knee angle)
        valid_knee = ~np.isnan(K)
        if np.any(valid_knee):
            knee_min_idx = np.nanargmin(K)
            events['knee_bend_time'] = T[knee_min_idx]
            events['knee_bend_angle'] = K[knee_min_idx]
        
        # 2. Contact proxy (highest wrist after knee bend)
        if 'knee_bend_time' in events and len(WY) > knee_min_idx:
            post_knee = slice(knee_min_idx, None)
            valid_wrist = ~np.isnan(WY[post_knee])
            if np.any(valid_wrist):
                contact_idx = knee_min_idx + np.nanargmin(WY[post_knee])
                events['contact_time'] = T[contact_idx]
        
        # 3. Maximum hip-shoulder separation (power generation)
        valid_sep = ~np.isnan(S)
        if np.any(valid_sep):
            max_sep_idx = np.nanargmax(S)
            events['max_separation_time'] = T[max_sep_idx]
            events['max_separation_angle'] = S[max_sep_idx]
        
        # 4. Maximum elbow extension velocity
        if len(E) > 1:
            elbow_vel = np.gradient(E, T)
            valid_vel = ~np.isnan(elbow_vel)
            if np.any(valid_vel):
                max_vel_idx = np.nanargmax(np.abs(elbow_vel))
                events['max_elbow_velocity_time'] = T[max_vel_idx]
        
        return events
    
    def _calculate_serve_phases(self, T: np.ndarray, K: np.ndarray, E: np.ndarray, 
                               S: np.ndarray, events: Dict[str, float]) -> Dict[str, Dict]:
        """Calculate metrics for each serve phase"""
        phases = {
            'preparation': {},
            'loading': {},
            'acceleration': {},
            'contact': {},
            'follow_through': {}
        }
        
        if 'knee_bend_time' in events and 'contact_time' in events:
            knee_time = events['knee_bend_time']
            contact_time = events['contact_time']
            
            # Define phase boundaries
            prep_end = knee_time * 0.7  # 70% to knee bend
            loading_end = knee_time
            accel_end = contact_time
            
            phases['preparation']['duration'] = prep_end
            phases['loading']['duration'] = loading_end - prep_end
            phases['acceleration']['duration'] = accel_end - loading_end
            
            # Calculate drive-to-contact duration (key metric)
            phases['drive_to_contact_ms'] = (contact_time - knee_time) * 1000
        
        return phases
    
    def _calculate_metrics(self, K: np.ndarray, E: np.ndarray, S: np.ndarray, 
                          T: np.ndarray, events: Dict[str, float]) -> Dict[str, float]:
        """Calculate key performance metrics"""
        metrics = {}
        
        # Knee metrics
        valid_knee = ~np.isnan(K)
        if np.any(valid_knee):
            metrics['min_knee_angle'] = float(np.nanmin(K))
            metrics['max_knee_angle'] = float(np.nanmax(K))
            metrics['knee_range'] = metrics['max_knee_angle'] - metrics['min_knee_angle']
        
        # Elbow metrics
        valid_elbow = ~np.isnan(E)
        if np.any(valid_elbow):
            metrics['min_elbow_angle'] = float(np.nanmin(E))
            metrics['max_elbow_angle'] = float(np.nanmax(E))
            metrics['elbow_range'] = metrics['max_elbow_angle'] - metrics['min_elbow_angle']
        
        # Hip-shoulder separation metrics
        valid_sep = ~np.isnan(S)
        if np.any(valid_sep):
            metrics['max_hip_shoulder_sep'] = float(np.nanmax(S))
            metrics['avg_hip_shoulder_sep'] = float(np.nanmean(S[valid_sep]))
        
        # Timing metrics
        if 'knee_bend_time' in events and 'contact_time' in events:
            metrics['drive_to_contact_ms'] = (events['contact_time'] - events['knee_bend_time']) * 1000
        
        # Consistency metrics (coefficient of variation)
        if len(K[valid_knee]) > 1:
            metrics['knee_consistency'] = float(np.nanstd(K[valid_knee]) / np.nanmean(K[valid_knee]))
        if len(E[valid_elbow]) > 1:
            metrics['elbow_consistency'] = float(np.nanstd(E[valid_elbow]) / np.nanmean(E[valid_elbow]))
        
        return metrics
    
    def load_djokovic_baseline(self) -> Dict[str, Any]:
        """Load Djokovic's serve as baseline from existing analysis"""
        # Load the existing CSV data
        angles_df = pd.read_csv('/app/serve_angles.csv')
        
        # Extract key metrics from Djokovic's serve
        knee_angles = angles_df['right_knee_deg'].dropna().tolist()
        elbow_angles = angles_df['right_elbow_deg'].dropna().tolist()
        sep_angles = angles_df['hip_shoulder_sep_deg'].dropna().tolist()
        times = angles_df['time_s'].tolist()
        
        # Calculate baseline events and metrics
        K = np.array(knee_angles)
        E = np.array(elbow_angles)
        S = np.array(sep_angles)
        T = np.array(times)
        
        # Find key events for Djokovic
        key_events = self._find_key_events(T, K, E, S, np.full_like(K, np.nan))
        
        # Calculate baseline metrics
        metrics = self._calculate_metrics(K, E, S, T, key_events)
        
        return {
            "player": "Novak Djokovic",
            "timestamps": times,
            "knee_angles": knee_angles,
            "elbow_angles": elbow_angles,
            "hip_shoulder_sep": sep_angles,
            "key_events": key_events,
            "metrics": metrics,
            "serve_quality_score": 95.0  # Professional baseline score
        }


class ServeComparator:
    def __init__(self):
        self.weight_factors = {
            'knee_efficiency': 0.25,
            'elbow_timing': 0.25,
            'hip_shoulder_power': 0.20,
            'serve_rhythm': 0.15,
            'consistency': 0.15
        }
    
    def compare_serves(self, user_metrics: Dict[str, Any], 
                     pro_baseline: Dict[str, Any]) -> Dict[str, Any]:
        """Compare user serve metrics with professional baseline"""
        comparison = {}
        
        user_m = user_metrics['metrics']
        pro_m = pro_baseline['metrics']
        
        # Knee comparison
        knee_diff = abs(user_m.get('min_knee_angle', 0) - pro_m.get('min_knee_angle', 0))
        knee_score = max(0, 100 - (knee_diff / 2))  # 2 degrees = 1 point penalty
        
        comparison['knee_analysis'] = {
            'user_min_angle': user_m.get('min_knee_angle', 0),
            'pro_min_angle': pro_m.get('min_knee_angle', 0),
            'difference': knee_diff,
            'score': knee_score,
            'optimal_range': [pro_m.get('min_knee_angle', 0) - 5, pro_m.get('min_knee_angle', 0) + 5]
        }
        
        # Elbow comparison
        elbow_diff = abs(user_m.get('max_elbow_angle', 0) - pro_m.get('max_elbow_angle', 0))
        elbow_score = max(0, 100 - elbow_diff)
        
        comparison['elbow_analysis'] = {
            'user_max_angle': user_m.get('max_elbow_angle', 0),
            'pro_max_angle': pro_m.get('max_elbow_angle', 0),
            'difference': elbow_diff,
            'score': elbow_score
        }
        
        # Hip-shoulder separation comparison
        sep_diff = abs(user_m.get('max_hip_shoulder_sep', 0) - pro_m.get('max_hip_shoulder_sep', 0))
        sep_score = max(0, 100 - (sep_diff * 2))  # More sensitive to rotation differences
        
        comparison['hip_shoulder_analysis'] = {
            'user_max_separation': user_m.get('max_hip_shoulder_sep', 0),
            'pro_max_separation': pro_m.get('max_hip_shoulder_sep', 0),
            'difference': sep_diff,
            'score': sep_score
        }
        
        # Timing comparison
        user_timing = user_metrics.get('phases', {}).get('drive_to_contact_ms', 0)
        pro_timing = pro_baseline.get('key_events', {})
        pro_drive_time = 0
        if 'contact_time' in pro_timing and 'knee_bend_time' in pro_timing:
            pro_drive_time = (pro_timing['contact_time'] - pro_timing['knee_bend_time']) * 1000
        
        timing_diff = abs(user_timing - pro_drive_time) if pro_drive_time > 0 else 0
        timing_score = max(0, 100 - (timing_diff / 10))  # 10ms = 1 point penalty
        
        comparison['timing_analysis'] = {
            'user_drive_time_ms': user_timing,
            'pro_drive_time_ms': pro_drive_time,
            'difference_ms': timing_diff,
            'score': timing_score
        }
        
        # Overall serve quality score
        overall_score = (
            knee_score * self.weight_factors['knee_efficiency'] +
            elbow_score * self.weight_factors['elbow_timing'] +
            sep_score * self.weight_factors['hip_shoulder_power'] +
            timing_score * self.weight_factors['serve_rhythm']
        )
        
        comparison['overall_score'] = overall_score
        comparison['grade'] = self._get_grade(overall_score)
        
        return comparison
    
    def _get_grade(self, score: float) -> str:
        """Convert score to letter grade"""
        if score >= 90:
            return "A"
        elif score >= 80:
            return "B"
        elif score >= 70:
            return "C"
        elif score >= 60:
            return "D"
        else:
            return "F"
    
    def generate_recommendations(self, comparison: Dict[str, Any]) -> List[str]:
        """Generate specific improvement recommendations"""
        recommendations = []
        
        # Knee recommendations
        knee_analysis = comparison.get('knee_analysis', {})
        if knee_analysis.get('score', 100) < 80:
            user_angle = knee_analysis.get('user_min_angle', 0)
            pro_angle = knee_analysis.get('pro_min_angle', 0)
            
            if user_angle > pro_angle + 5:
                recommendations.append(
                    f"🦵 **Knee Drive**: Your knee bend is too shallow ({user_angle:.1f}°). "
                    f"Try to bend deeper to {pro_angle:.1f}° for more leg drive power."
                )
            elif user_angle < pro_angle - 5:
                recommendations.append(
                    f"🦵 **Knee Drive**: Your knee bend is too deep ({user_angle:.1f}°). "
                    f"Target {pro_angle:.1f}° for optimal power transfer."
                )
        
        # Elbow recommendations
        elbow_analysis = comparison.get('elbow_analysis', {})
        if elbow_analysis.get('score', 100) < 80:
            recommendations.append(
                "💪 **Elbow Extension**: Focus on explosive elbow extension through contact. "
                "Practice shadow serves emphasizing the 'throwing' motion."
            )
        
        # Hip-shoulder recommendations
        sep_analysis = comparison.get('hip_shoulder_analysis', {})
        if sep_analysis.get('score', 100) < 80:
            user_sep = sep_analysis.get('user_max_separation', 0)
            pro_sep = sep_analysis.get('pro_max_separation', 0)
            
            if user_sep < pro_sep - 3:
                recommendations.append(
                    f"🔄 **Body Rotation**: Increase hip-shoulder separation to {pro_sep:.1f}° "
                    f"(currently {user_sep:.1f}°). Focus on coiling your torso more in preparation."
                )
        
        # Timing recommendations
        timing_analysis = comparison.get('timing_analysis', {})
        if timing_analysis.get('score', 100) < 80:
            timing_diff = timing_analysis.get('difference_ms', 0)
            if timing_diff > 20:  # More than 20ms difference
                recommendations.append(
                    f"⏱️ **Serve Timing**: Your leg drive to contact timing needs adjustment. "
                    f"Practice maintaining rhythm - aim for smoother acceleration phase."
                )
        
        # Overall recommendations
        overall_score = comparison.get('overall_score', 0)
        if overall_score < 70:
            recommendations.append(
                "🎯 **Focus Areas**: Work on basic serve mechanics with a coach. "
                "Consider video analysis of your serve motion for detailed feedback."
            )
        elif overall_score < 85:
            recommendations.append(
                "📈 **Consistency**: Your serve mechanics are good but need consistency. "
                "Practice the same motion repeatedly to build muscle memory."
            )
        else:
            recommendations.append(
                "🌟 **Excellent**: Your serve mechanics are very close to professional level! "
                "Focus on fine-tuning and maintaining this form under pressure."
            )
        
        return recommendations