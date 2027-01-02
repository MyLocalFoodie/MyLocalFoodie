"""Payslips API. The rules are in app/services/payslips/payslips_services.py."""
from functools import wraps

from flask import Blueprint, Response, g, jsonify, request

from app.services.payslips.payslips_services import MAX_LOGO_BYTES, NotAllowedError, PayslipService
from app.utils.auth.decorators import require_auth

__bpname__ = "feature_payslips"
__bpprefix__ = "/api/v1/payslips"
__bptag__ = "Payslips"
__bpdescription__ = "View your own payslips, and issue them for your company"

payslips_bp = blueprint = Blueprint(__bpname__, __name__, url_prefix=__bpprefix__)


def get_blueprint() -> Blueprint:
    return payslips_bp


@payslips_bp.after_request
def do_not_store(response):
    """Keep pay details out of the browser's cache, for shared computers."""
    response.headers["Cache-Control"] = "no-store"
    return response


def payslips_view(view):
    """Pass the view a PayslipService for the signed-in person, and report errors as JSON."""
    @wraps(view)
    @require_auth
    def wrapper(**kwargs):
        try:
            result = view(PayslipService(g.user.get("payroll_id")), **kwargs)
            return result if isinstance(result, Response) else jsonify(result)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        except NotAllowedError as e:
            return jsonify({"error": str(e)}), 403
        except LookupError as e:
            if type(e) is not LookupError:  # a KeyError or IndexError is a bug
                raise
            return jsonify({"error": str(e)}), 404
    return wrapper


@payslips_bp.get("")
@payslips_view
def get_overview(payslips):
    return payslips.get_overview()


@payslips_bp.get("/logo")
@payslips_view
def get_logo(payslips):
    """The picture at the top of the company's payslips."""
    return Response(payslips.get_logo(), mimetype="image/png")


@payslips_bp.put("/logo")
@payslips_view
def set_logo(payslips):
    """Form: logo, a JPEG, PNG or WebP picture. Replaces any they have."""
    file = request.files.get("logo")
    return payslips.set_logo(file.read(MAX_LOGO_BYTES + 1) if file else b"")


@payslips_bp.delete("/logo")
@payslips_view
def remove_logo(payslips):
    return payslips.remove_logo()


@payslips_bp.get("/employees/<linking_id>")
@payslips_view
def get_employee(payslips, linking_id):
    return payslips.get_employee(linking_id)


@payslips_bp.get("/employees/<linking_id>/hours")
@payslips_view
def get_hours(payslips, linking_id):
    """Query: start and end (YYYY-MM-DD), both included."""
    return payslips.get_hours(linking_id, request.args.get("start"), request.args.get("end"))


@payslips_bp.post("/estimate")
@payslips_view
def estimate(payslips):
    """
    Suggested tax and leave. Nothing is saved.
    JSON: taxable, ordinary_hours, payment_date, frequency, tax_category, study_loan.
    """
    return payslips.estimate(request.get_json(silent=True))


@payslips_bp.post("")
@payslips_view
def issue(payslips):
    """
    JSON: employee_id, period_start, period_end, payment_date (YYYY-MM-DD),
    business_number, pay_type ("hourly" or "salary"), annual_rate (salary only),
    earnings [{description, and either hours and rate, or amount}], tax,
    deductions [{description, paid_to, amount}], pension, pension_fund,
    leave [{kind, opening, accrued, taken}] in hours, frequency, tax_category, study_loan.
    """
    return payslips.issue(request.get_json(silent=True))


@payslips_bp.get("/<payslip_id>")
@payslips_view
def get_payslip(payslips, payslip_id):
    return payslips.get_payslip(payslip_id)


@payslips_bp.post("/<payslip_id>/cancel")
@payslips_view
def cancel(payslips, payslip_id):
    """JSON: reason."""
    return payslips.cancel(payslip_id, request.get_json(silent=True))
