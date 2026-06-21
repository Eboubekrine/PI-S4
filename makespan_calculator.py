#!/usr/bin/env python3
"""
Générateur de données de makespan pour l'entraînement ML
Version simplifiée et robuste
"""

import os
import json
import time
from msrcpsp_final import MSRCPSPParser, MSRCPSPScheduler
import sys
sys.path.append(os.path.abspath(os.path.dirname(__file__)))
from src.validation.schedule_validator import ScheduleValidator

import argparse

def calculate_makespans_for_instances(instances_dir="./Instances", 
                                    results_dir="./resultats", 
                                    max_instances=None, strict=True):
    """Calcule les makespans pour un ensemble d'instances"""
    
    # Créer les dossiers nécessaires
    os.makedirs(results_dir, exist_ok=True)
    makespan_details_dir = os.path.join(results_dir, "makespan_details")
    os.makedirs(makespan_details_dir, exist_ok=True)
    
    # Algorithmes à tester
    algorithms = ['EST', 'LFT', 'MSLF', 'MNSLK', 'SPT', 'LPT', 'FCFS', 'LST', 'GRPW', 'GRPW*', 'MIS']
    
    print(f"Starting makespan data generation")
    print(f"Instance directory: {instances_dir}")
    print(f"Results directory: {results_dir}")
    print(f"Algorithms: {algorithms}")
    print(f"Maximum instances: {max_instances}")
    
    # Trouver les fichiers d'instances
    instance_files = [f for f in os.listdir(instances_dir) if f.endswith('.msrcp')]
    if max_instances is not None:
        instance_files = instance_files[:max_instances]
    
    print(f"Fichiers trouvés: {len(instance_files)}")
    
    all_results = {}
    successful_instances = 0
    excluded_instances = 0
    
    # Statistiques pour le dataset quality report
    report_stats = {
        "total_instances_found": len(instance_files),
        "total_instances_processed": 0,
        "valid_instances": 0,
        "excluded_instances": 0,
        "exclusion_reasons": {},
        "rules_per_instance": len(algorithms),
        "invalid_schedules_by_rule": {algo: 0 for algo in algorithms},
    }
    
    for i, filename in enumerate(instance_files):
        instance_name = filename.replace('.msrcp', '')
        filepath = os.path.join(instances_dir, filename)
        
        print(f"\n[{i+1}/{len(instance_files)}] Traitement de {instance_name}")
        
        try:
            # Parser l'instance
            instance = MSRCPSPParser.parse_file(filepath)
            scheduler = MSRCPSPScheduler(instance)
            
            instance_results = {
                'instance': instance_name,
                'instance_info': {
                    'num_activities': instance.num_activities,
                    'num_resources': instance.num_resources,
                    'num_skills': instance.num_skills
                },
                'results': {}
            }
            
            # Tester chaque algorithme
            for algo in algorithms:
                print(f"  Test {algo}...", end=" ")
                try:
                    start_time = time.time()
                    makespan, schedule = scheduler.schedule_with_priority(algo, strict=strict)
                    duration = time.time() - start_time
                    
                    instance_results['results'][algo] = {
                        'makespan': float(makespan) if makespan != float('inf') else None,
                        'duration': duration,
                        'success': makespan != float('inf')
                    }
                    
                    if makespan != float('inf') and makespan > 0:
                        # Validate the schedule strictly
                        validation = ScheduleValidator.validate(instance, schedule, float(makespan))
                        if not validation["is_valid"]:
                            print(f"[ERROR] Invalide: {validation['errors'][0] if validation['errors'] else 'Unknown error'}")
                            instance_results['results'][algo] = {
                                'makespan': None,
                                'duration': duration,
                                'success': False,
                                'error': f"Validation failed: {validation['errors'][0] if validation['errors'] else 'Unknown error'}"
                            }
                            report_stats["invalid_schedules_by_rule"][algo] += 1
                        else:
                            print(f"[OK] {makespan}")
                    else:
                        print(f"[ERROR] Infini ou échec")
                        report_stats["invalid_schedules_by_rule"][algo] += 1
                        
                except Exception as e:
                    print(f"[ERROR] Erreur: {e}")
                    instance_results['results'][algo] = {
                        'makespan': None,
                        'duration': 0,
                        'success': False,
                        'error': str(e)
                    }
            
            report_stats["total_instances_processed"] += 1
            
            # Vérifier si l'instance est valide pour le ML (au moins un algo a réussi)
            valid_algos = sum(1 for algo, res in instance_results['results'].items() if res.get('success', False))
            if valid_algos == 0:
                excluded_instances += 1
                reason = "No valid schedule found for any priority rule"
                report_stats["exclusion_reasons"][reason] = report_stats["exclusion_reasons"].get(reason, 0) + 1
            else:
                successful_instances += 1
                all_results[instance_name] = instance_results
                
                # Sauvegarder uniquement les instances valides
                output_file = os.path.join(makespan_details_dir, f"{instance_name}_makespans.json")
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(instance_results, f, indent=2, ensure_ascii=False)
            
        except Exception as e:
            print(f"[ERROR] Erreur générale avec {instance_name}: {e}")
            report_stats["total_instances_processed"] += 1
            excluded_instances += 1
            reason = str(e)
            report_stats["exclusion_reasons"][reason] = report_stats["exclusion_reasons"].get(reason, 0) + 1
    
    report_stats["valid_instances"] = successful_instances
    report_stats["excluded_instances"] = excluded_instances
    summary = {
        'total_instances': len(instance_files),
        'successful_instances': successful_instances,
        'success_rate': (successful_instances / len(instance_files) * 100) if instance_files else 0,
        'algorithms': algorithms,
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
    }
    
    # Sauvegarder le résumé
    summary_file = os.path.join(results_dir, "makespan_summary.json")
    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
        
    os.makedirs("outputs/reports", exist_ok=True)
    report_json = "outputs/reports/dataset_quality_report.json"
    with open(report_json, 'w', encoding='utf-8') as f:
        json.dump(report_stats, f, indent=2)
        
    report_md = "outputs/reports/dataset_quality_report.md"
    with open(report_md, 'w', encoding='utf-8') as f:
        f.write("# Dataset Quality Report\n\n")
        f.write(f"- Total instances found: {report_stats['total_instances_found']}\n")
        f.write(f"- Total instances processed: {report_stats['total_instances_processed']}\n")
        f.write(f"- Valid instances: {report_stats['valid_instances']}\n")
        f.write(f"- Excluded instances: {report_stats['excluded_instances']}\n\n")
        f.write("## Exclusion Reasons\n")
        for reason, count in report_stats['exclusion_reasons'].items():
            f.write(f"- {reason}: {count}\n")
        f.write("\n## Invalid Schedules by Rule\n")
        for rule, count in report_stats['invalid_schedules_by_rule'].items():
            f.write(f"- {rule}: {count}\n")
    
    print("\nFinished!")
    print(f"Instances traitées et valides: {successful_instances}/{len(instance_files)}")
    print(f"Taux de réussite: {summary['success_rate']:.1f}%")
    print(f"Résultats sauvegardés dans: {results_dir}")
    print(f"Rapport de qualité généré dans: {report_json} et {report_md}")
    
    return all_results, summary

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Generate makespan dataset for MSRCPSP.')
    parser.add_argument('--strict', action='store_true', help='Use strict scheduling mode without relaxation.')
    parser.add_argument('--limit', type=int, default=None, help='Limit number of instances to process.')
    args = parser.parse_args()
    
    calculate_makespans_for_instances(max_instances=args.limit, strict=args.strict)
