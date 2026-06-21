import sys
import os
from typing import List, Tuple, Dict, Any

# Ajouter le répertoire parent au chemin pour pouvoir importer msrcpsp_final
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

try:
    from msrcpsp_final import ProjectInstance, Activity, Resource
except ImportError:
    # Cas où le module n'est pas encore disponible ou lors des tests isolés
    pass

class ScheduleValidator:
    """
    Validateur strict pour les ordonnancements MSRCPSP.
    Aucune relaxation n'est permise (les compétences et niveaux doivent être strictement respectés).
    """

    @staticmethod
    def validate(instance: 'ProjectInstance', schedule: List[Tuple[int, int, int, List[int]]], expected_makespan: float) -> Dict[str, Any]:
        result = {
            "is_valid": True,
            "errors": [],
            "scheduled_tasks": len(schedule),
            "total_tasks": instance.num_activities,
            "precedence_violations": 0,
            "resource_conflicts": 0,
            "skill_violations": 0,
            "level_violations": 0,
            "computed_makespan": 0
        }

        # 1 & 2. Vérifier que toutes les activités sont ordonnancées exactement une fois
        scheduled_activity_ids = [s[0] for s in schedule]
        if len(set(scheduled_activity_ids)) != len(scheduled_activity_ids):
            result["is_valid"] = False
            result["errors"].append("Duplicate activities found in schedule.")
        
        missing_activities = set(range(instance.num_activities)) - set(scheduled_activity_ids)
        if missing_activities:
            result["is_valid"] = False
            result["errors"].append(f"Missing activities in schedule: {missing_activities}")

        # Indexer l'ordonnancement par ID d'activité
        # format: dict[activity_id] = (start_time, end_time, assigned_resources)
        schedule_dict = {s[0]: (s[1], s[2], s[3]) for s in schedule}

        # Indexer les ressources
        resource_dict = {r.id: r for r in instance.resources}

        resource_timeline = {r.id: [] for r in instance.resources}
        max_end_time = 0

        for act_id, (start, end, res_ids) in schedule_dict.items():
            activity = instance.activities[act_id]

            # 9 & 10. Cohérence des temps et de la durée
            if end < start:
                result["is_valid"] = False
                result["errors"].append(f"Activity {act_id} ends before it starts.")
            
            if (end - start) != activity.duration:
                result["is_valid"] = False
                result["errors"].append(f"Activity {act_id} duration mismatch. Expected {activity.duration}, got {end - start}.")

            max_end_time = max(max_end_time, end)

            # 3 & 4. Vérification des précédences
            for pred_id in activity.predecessors:
                if pred_id in schedule_dict:
                    pred_end = schedule_dict[pred_id][1]
                    if start < pred_end:
                        result["is_valid"] = False
                        result["precedence_violations"] += 1
                        result["errors"].append(f"Precedence violation: Activity {act_id} starts at {start} before predecessor {pred_id} finishes at {pred_end}.")
                else:
                    # Traité par la vérification des activités manquantes
                    pass

            # Vérification des ressources
            if activity.duration > 0:
                for res_id in res_ids:
                    if res_id not in resource_dict:
                        result["is_valid"] = False
                        result["errors"].append(f"Activity {act_id} assigned to unknown resource {res_id}.")
                        continue
                    
                    # 5 & 6. Chevauchement des ressources
                    for (r_start, r_end, r_act_id) in resource_timeline[res_id]:
                        if not (end <= r_start or start >= r_end):
                            result["is_valid"] = False
                            result["resource_conflicts"] += 1
                            result["errors"].append(f"Resource {res_id} overlap between activity {act_id} and {r_act_id}.")
                    
                    resource_timeline[res_id].append((start, end, act_id))

                # 7 & 8. Vérification des compétences et niveaux
                # Les ressources assignées doivent couvrir collectivement les exigences de l'activité
                for skill_idx, req_count in enumerate(activity.skill_requirements):
                    if req_count > 0:
                        capable_resources = 0
                        req_level = activity.skill_level_requirements[skill_idx] if skill_idx < len(activity.skill_level_requirements) else 0

                        for res_id in res_ids:
                            if res_id in resource_dict:
                                res = resource_dict[res_id]
                                has_skill = (skill_idx < len(res.skills) and res.skills[skill_idx] > 0)
                                has_level = True
                                if req_level > 0:
                                    res_level = res.skill_levels[skill_idx] if skill_idx < len(res.skill_levels) else 0
                                    if res_level < req_level:
                                        has_level = False

                                if has_skill and has_level:
                                    capable_resources += 1
                        
                        if capable_resources < req_count:
                            result["is_valid"] = False
                            
                            # Vérifier si c'est un problème de compétence ou de niveau
                            level_issue = False
                            skill_issue = False
                            # Compter combien ont la compétence sans le niveau
                            skills_without_level = 0
                            for res_id in res_ids:
                                if res_id in resource_dict:
                                    res = resource_dict[res_id]
                                    if skill_idx < len(res.skills) and res.skills[skill_idx] > 0:
                                        skills_without_level += 1
                            
                            if skills_without_level >= req_count:
                                result["level_violations"] += 1
                                result["errors"].append(f"Activity {act_id} skill {skill_idx} level violation. Needed {req_count} at level {req_level}.")
                            else:
                                result["skill_violations"] += 1
                                result["errors"].append(f"Activity {act_id} skill {skill_idx} coverage violation. Needed {req_count}, got {capable_resources}.")

        # 11 & 12. Vérification du makespan
        result["computed_makespan"] = max_end_time
        
        # Le schedule est considéré invalide si le expected_makespan != max_end_time 
        # (sauf si expected_makespan est None ou inf, signifiant un échec d'ordonnancement attendu)
        if expected_makespan != float('inf') and expected_makespan is not None:
            if max_end_time != expected_makespan:
                result["is_valid"] = False
                result["errors"].append(f"Makespan mismatch. Schedule max end time is {max_end_time}, expected {expected_makespan}.")

        if not result["is_valid"]:
            result["computed_makespan"] = None

        return result
