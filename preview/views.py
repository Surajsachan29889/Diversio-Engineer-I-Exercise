from django.shortcuts import render
from django.core.exceptions import ValidationError
from .analyzer import HRISAnalyzer

def upload_preview(request):
    context = {}
    if request.method == 'POST':
        if 'csv_file' not in request.FILES:
            context['error'] = 'Please select a file to upload.'
            return render(request, 'preview/upload.html', context)
        
        csv_file = request.FILES['csv_file']
        if not csv_file.name.endswith('.csv'):
            context['error'] = 'File is not CSV type.'
            return render(request, 'preview/upload.html', context)
        
        try:
            # Read file content
            file_data = csv_file.read().decode('utf-8')
            
            # Analyze
            analyzer = HRISAnalyzer()
            analyzer.analyze(file_data)
            
            # If the file is completely empty or missing headers, handle it:
            if analyzer.errors and analyzer.errors[0]['row'] == 1 and 'File is empty' in analyzer.errors[0]['message']:
                context['error'] = analyzer.errors[0]['message']
            else:
                context['results'] = {
                    'total_rows': analyzer.total_rows,
                    'accepted_count': len(analyzer.accepted_employees),
                    'errors': analyzer.errors,
                    'roots': [analyzer.accepted_employees[r] for r in analyzer.roots],
                    'managers': [],
                    'cycles': [analyzer.accepted_employees[c] for c in analyzer.cyclic_employees]
                }
                
                # Format managers
                for mgr_id, count in analyzer.managers_counts.items():
                    mgr_data = analyzer.accepted_employees.get(mgr_id)
                    if mgr_data:
                        context['results']['managers'].append({
                            'data': mgr_data,
                            'count': count
                        })
                
                # Sort managers by count descending
                context['results']['managers'].sort(key=lambda x: x['count'], reverse=True)

        except UnicodeDecodeError:
            context['error'] = 'File must be UTF-8 encoded.'
        except Exception as e:
            context['error'] = f'An error occurred while parsing the file: {str(e)}'
            
    return render(request, 'preview/upload.html', context)
