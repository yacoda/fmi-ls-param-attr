#include <math.h>
#include "config.h"
#include "model.h"

static const double q_out_nominal[N_OUT] = { 0.5, 0.25 }; // constant per-element nominal of q_out


void setStartValues(ModelInstance *comp) {
    M(h)           = 3.0; // the guess h_t for the default parameters
    M(h_start)     = 3.0;
    M(h_start_set) = false;
    M(der_h)       = 0;
    M(q_in)        = 0;
    M(A)           = 2.0;
    M(c)[0]        = 0.4;
    M(c)[1]        = 0.2;
    M(h_b)         = 0.5;
    M(h_t)         = 3.0;
    for (int i = 0; i < N_OUT; i++) {
        M(q_out)[i] = 0;
    }
}

// initial equation der(h) = 0, solved with Newton from the guess for h
static Status solveSteadyState(ModelInstance *comp) {

    double c_sum = 0;
    for (int i = 0; i < N_OUT; i++) {
        c_sum += M(c)[i];
    }
    if (c_sum == 0) {
        logError(comp, "No steady state: the outflow coefficients sum to zero.");
        return Error;
    }

    // the guess is the value the importer set before Initialization Mode,
    // or else the start attribute h_t
    double h = M(h_start_set) ? M(h_start) : M(h_t);

    // residual f(h) = q_in - sum(c)*(h - h_b), so f'(h) = -sum(c);
    // as f is linear, Newton converges in one step
    for (int k = 0; k < 20; k++) {
        const double f = M(q_in) - c_sum * (h - M(h_b));
        if (fabs(f) <= 1e-12 * (1 + fabs(M(q_in)))) {
            break;
        }
        h += f / c_sum;
    }

    M(h) = h;
    return OK;
}

Status calculateValues(ModelInstance *comp) {

    if (comp->state == InitializationMode) {
        Status status = solveSteadyState(comp);
        if (status > Warning) {
            return status;
        }
    }

    double q_out_sum = 0;
    for (int i = 0; i < N_OUT; i++) {
        M(q_out)[i] = M(c)[i] * (M(h) - M(h_b));
        q_out_sum += M(q_out)[i];
    }
    M(der_h) = (M(q_in) - q_out_sum) / M(A);

    // attributes that depend on parameters
    M(h_range) = M(h_t) - M(h_b);                     // nominal of h
    for (int i = 0; i < N_OUT; i++) {
        M(q_out_max)[i] = M(c)[i] * (M(h_t) - M(h_b)); // max of q_out, per element
    }

    return OK;
}

static Status getArray(ModelInstance* comp, const double array[], double values[], size_t nValues, size_t* index) {
    ASSERT_NVALUES(N_OUT);
    for (int i = 0; i < N_OUT; i++) {
        values[(*index)++] = array[i];
    }
    return OK;
}

Status getFloat64(ModelInstance* comp, ValueReference vr, double values[], size_t nValues, size_t* index) {

    Status status = calculateValues(comp);
    if (status > Warning) {
        return status;
    }

    switch (vr) {
        case vr_q_out:         return getArray(comp, M(q_out), values, nValues, index);
        case vr_c:             return getArray(comp, M(c), values, nValues, index);
        case vr_q_out_max:     return getArray(comp, M(q_out_max), values, nValues, index);
        case vr_q_out_nominal: return getArray(comp, q_out_nominal, values, nValues, index);
        default:
            break;
    }

    ASSERT_NVALUES(1);

    switch (vr) {
        case vr_time:    values[(*index)++] = comp->time; return OK;
        case vr_h:       values[(*index)++] = M(h);       return OK;
        case vr_der_h:   values[(*index)++] = M(der_h);   return OK;
        case vr_q_in:    values[(*index)++] = M(q_in);    return OK;
        case vr_A:       values[(*index)++] = M(A);       return OK;
        case vr_h_b:     values[(*index)++] = M(h_b);     return OK;
        case vr_h_t:     values[(*index)++] = M(h_t);     return OK;
        case vr_h_range: values[(*index)++] = M(h_range); return OK;
        default:
            logError(comp, "Get Float64 is not allowed for value reference %u.", vr);
            return Error;
    }
}

Status setFloat64(ModelInstance* comp, ValueReference vr, const double values[], size_t nValues, size_t* index) {

    if (vr == vr_c) {
        ASSERT_NVALUES(N_OUT);
        for (int i = 0; i < N_OUT; i++) {
            M(c)[i] = values[(*index)++];
        }
        return OK;
    }

    ASSERT_NVALUES(1);

    switch (vr) {
        case vr_h:
            // h has initial="approx": the importer can set its guess only before Initialization Mode
            if (comp->state != Instantiated) {
                logError(comp, "h can only be set in Instantiated.");
                return Error;
            }
            M(h)           = values[(*index)++];
            M(h_start)     = M(h);
            M(h_start_set) = true;
            return OK;
        case vr_q_in: M(q_in) = values[(*index)++]; return OK;
        case vr_A:    M(A)    = values[(*index)++]; return OK;
        case vr_h_b:  M(h_b)  = values[(*index)++]; return OK;
        case vr_h_t:  M(h_t)  = values[(*index)++]; return OK;
        default:
            logError(comp, "Set Float64 is not allowed for value reference %u.", vr);
            return Error;
    }
}

size_t getNumberOfContinuousStates(ModelInstance* comp) {
    UNUSED(comp);
    return 1;
}

Status getContinuousStates(ModelInstance *comp, double x[], size_t nx) {
    UNUSED(nx);
    x[0] = M(h);
    return OK;
}

Status setContinuousStates(ModelInstance *comp, const double x[], size_t nx) {
    UNUSED(nx);
    M(h) = x[0];
    return calculateValues(comp);
}

Status getDerivatives(ModelInstance *comp, double dx[], size_t nx) {
    UNUSED(nx);
    Status status = calculateValues(comp);
    dx[0] = M(der_h);
    return status;
}

Status getNominalsOfContinuousStates(ModelInstance *comp, double nominals[], size_t nx) {
    UNUSED(nx);
    Status status = calculateValues(comp);
    nominals[0] = M(h_range);
    return status;
}

Status eventUpdate(ModelInstance *comp) {

    comp->valuesOfContinuousStatesChanged   = false;
    comp->nominalsOfContinuousStatesChanged = false;
    comp->terminateSimulation               = false;
    comp->nextEventTimeDefined              = false;

    return OK;
}
