from odoo import fields, models, _, api

class MrpWorkcenter(models.Model):
    _inherit = "mrp.workcenter"

    def get_all_alternatives(self):
        """Đệ quy lấy tất cả các workcenter thay thế (bao gồm chính nó).
        Đã xử lý trường hợp vòng lặp dữ liệu để tránh chạy vô hạn.
        """
        alternatives = set()
        visited = set()
        def _collect_alternatives(workcenter):
            if workcenter.id in visited:
                # Nếu đã duyệt qua workcenter này thì bỏ qua để tránh vòng lặp vô hạn
                # Tách visited cho tường minh hơn
                return
            visited.add(workcenter.id)
            alternatives.add(workcenter.id)
            for alt in workcenter.alternative_workcenter_ids:
                _collect_alternatives(alt)
        _collect_alternatives(self)
        return list(alternatives)