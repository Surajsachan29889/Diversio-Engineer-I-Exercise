import csv
import io
from typing import Dict, List, Any, Tuple

class HRISAnalyzer:
    def __init__(self):
        self.total_rows = 0
        self.errors = []  # List of {'row': int, 'message': str}
        self.accepted_employees = {}  # employee_id -> data
        self.roots = []  # List of employee_ids
        self.managers_counts = {}  # manager_id -> count
        self.cyclic_employees = []  # List of employee_ids

    def analyze(self, file_content: str):
        # Handle BOM if present
        if file_content.startswith('\ufeff'):
            file_content = file_content[1:]

        reader = csv.DictReader(io.StringIO(file_content))
        
        # Check required headers
        if not reader.fieldnames:
            self.errors.append({'row': 1, 'message': 'File is empty or missing headers'})
            return

        expected_headers = {'employee_id', 'employee_name', 'email', 'manager_id', 'manager_email', 'department'}
        actual_headers = set([h.strip() for h in reader.fieldnames if h])
        
        if not expected_headers.issubset(actual_headers):
            missing = expected_headers - actual_headers
            self.errors.append({'row': 1, 'message': f'Missing required headers: {", ".join(missing)}'})
            return

        raw_rows = []
        id_counts = {}
        email_counts = {}

        # Pass 1: Parse, Normalize, Identity rules
        for i, row in enumerate(reader, start=2):
            self.total_rows += 1
            
            # Normalize
            normalized_row = {}
            for k, v in row.items():
                if k is None:
                    continue
                k_norm = k.strip()
                v_norm = v.strip() if v else ''
                normalized_row[k_norm] = v_norm
            
            emp_id = normalized_row.get('employee_id', '')
            email = normalized_row.get('email', '').lower()
            manager_id = normalized_row.get('manager_id', '')
            manager_email = normalized_row.get('manager_email', '').lower()
            
            # Put normalized back
            normalized_row['email'] = email
            normalized_row['manager_email'] = manager_email
            
            row_data = {
                'row_num': i,
                'data': normalized_row,
                'emp_id': emp_id,
                'email': email,
                'manager_id': manager_id,
                'manager_email': manager_email
            }
            
            raw_rows.append(row_data)

            if not emp_id or not email:
                # We still count for duplicates? Wait, if it's blank it shouldn't invalidate others.
                pass
            else:
                id_counts[emp_id] = id_counts.get(emp_id, 0) + 1
                email_counts[email] = email_counts.get(email, 0) + 1

        # Pass 2: Filter invalid identities
        valid_rows = []
        employees_by_id = {}
        employees_by_email = {}

        for r in raw_rows:
            emp_id = r['emp_id']
            email = r['email']
            row_num = r['row_num']

            if not emp_id or not email:
                self.errors.append({'row': row_num, 'message': 'employee_id and email are required.'})
                continue
            
            if id_counts[emp_id] > 1:
                self.errors.append({'row': row_num, 'message': f'Duplicate employee_id: {emp_id}'})
                continue
                
            if email_counts[email] > 1:
                self.errors.append({'row': row_num, 'message': f'Duplicate email: {email}'})
                continue

            valid_rows.append(r)
            employees_by_id[emp_id] = r
            employees_by_email[email] = r

        # Pass 3: Manager rules & Hierarchy
        final_relationships = {}  # employee_id -> resolved_manager_id

        for r in valid_rows:
            emp_id = r['emp_id']
            manager_id = r['manager_id']
            manager_email = r['manager_email']
            row_num = r['row_num']

            # Base accepted employee
            self.accepted_employees[emp_id] = r['data']

            # Resolve manager
            resolved_mgr_by_id = None
            resolved_mgr_by_email = None

            if not manager_id and not manager_email:
                # Root
                self.roots.append(emp_id)
                continue
            
            error_found = False

            if manager_id:
                if manager_id not in employees_by_id:
                    self.errors.append({'row': row_num, 'message': f'Manager ID {manager_id} not found or invalid.'})
                    error_found = True
                else:
                    resolved_mgr_by_id = manager_id

            if manager_email:
                if manager_email not in employees_by_email:
                    self.errors.append({'row': row_num, 'message': f'Manager email {manager_email} not found or invalid.'})
                    error_found = True
                else:
                    resolved_mgr_by_email = employees_by_email[manager_email]['emp_id']

            if error_found:
                continue

            # Check conflicts
            if manager_id and manager_email:
                if resolved_mgr_by_id != resolved_mgr_by_email:
                    self.errors.append({'row': row_num, 'message': 'manager_id and manager_email point to different employees.'})
                    continue
            
            final_mgr_id = resolved_mgr_by_id or resolved_mgr_by_email

            if final_mgr_id == emp_id:
                self.errors.append({'row': row_num, 'message': 'Employee cannot manage themselves.'})
                continue

            # Valid manager
            final_relationships[emp_id] = final_mgr_id
            self.managers_counts[final_mgr_id] = self.managers_counts.get(final_mgr_id, 0) + 1

        # Pass 4: Cycles detection
        # We need to find members of a reporting cycle.
        # final_relationships is a directed graph where edges point to managers.
        
        visited = set()
        for emp in list(final_relationships.keys()):
            if emp in visited:
                continue
                
            path_visited = {}
            curr = emp
            idx = 0
            
            while curr:
                if curr in path_visited:
                    # Cycle found!
                    cycle_start_idx = path_visited[curr]
                    # Get all members in cycle
                    cycle_members = [node for node, pos in path_visited.items() if pos >= cycle_start_idx]
                    self.cyclic_employees.extend(cycle_members)
                    
                    # Mark all as visited
                    for node in path_visited:
                        visited.add(node)
                    break
                    
                if curr in visited:
                    # Hit a previously fully processed node
                    for node in path_visited:
                        visited.add(node)
                    break

                path_visited[curr] = idx
                idx += 1
                curr = final_relationships.get(curr)
                
            if not curr:
                # Reached a root or someone with no manager
                for node in path_visited:
                    visited.add(node)

        # Remove duplicates from cyclic_employees if any
        self.cyclic_employees = list(set(self.cyclic_employees))
