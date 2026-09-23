import { axiosInstance } from '@/shared/config';

export interface Branch {
  id: number;
  name: string;
  phone?: string;
  note?: string | null;
  customer_activity_place?: string | null;
  laboratory_id: number;
  department_id?: number;
  created_at: string;
  updated_at: string;
  deleted_at?: string;
}

/** Данные для создания филиала. */
export interface BranchCreate {
  name: string;
  phone?: string;
  note?: string | null;
  customer_activity_place?: string | null;
  laboratory_id: number;
  department_id?: number;
  test_object_ids?: number[];
}

/** Данные для обновления филиала. */
export interface BranchUpdate {
  name?: string;
  phone?: string | null;
  note?: string | null;
  customer_activity_place?: string | null;
}

export interface BranchTestObjectItem {
  id: number;
  name: string;
}

export interface BranchTestObjectsResponse {
  items: BranchTestObjectItem[];
}

/** API филиалов. */
export const branchesApi = {
  getBranches: async (
    laboratoryId?: number,
    departmentId?: number,
    params?: {
      search?: string;
      sort_by?: string;
      sort_order?: string;
    }
  ): Promise<{ items: Branch[] }> => {
    const queryParams: Record<string, unknown> = {
      ...params,
    };

    if (laboratoryId) {
      queryParams.laboratory_id = laboratoryId;
    }

    if (departmentId) {
      queryParams.department_id = departmentId;
    }

    const response = await axiosInstance.get<Branch[]>('/api/branches/', {
      params: queryParams,
    });
    return { items: response.data };
  },

  getBranch: async (id: number): Promise<Branch> => {
    const response = await axiosInstance.get<Branch>(`/api/branches/${id}/`);
    return response.data;
  },

  createBranch: async (data: BranchCreate): Promise<Branch> => {
    const response = await axiosInstance.post<Branch>('/api/branches/', data);
    return response.data;
  },

  updateBranch: async (id: number, data: BranchUpdate): Promise<Branch> => {
    const response = await axiosInstance.patch<Branch>(`/api/branches/${id}/`, data);
    return response.data;
  },

  deleteBranch: async (id: number): Promise<void> => {
    await axiosInstance.delete(`/api/branches/${id}/`);
  },

  getBranchTestObjects: async (branchId: number): Promise<BranchTestObjectsResponse> => {
    const response = await axiosInstance.get<BranchTestObjectsResponse>(
      `/api/branches/${branchId}/test-objects/`
    );
    return response.data;
  },

  replaceBranchTestObjects: async (
    branchId: number,
    testObjectIds: number[]
  ): Promise<BranchTestObjectsResponse> => {
    const response = await axiosInstance.put<BranchTestObjectsResponse>(
      `/api/branches/${branchId}/test-objects/`,
      { test_object_ids: testObjectIds }
    );
    return response.data;
  },
};
