#include<stdio.h>
#define N 6

void select_sort(int a[]);

void select_sort(int a[]){
	int i,j,p,t;
	for(i=0;i<N-1;i++){
		p=i;
		for(j=i;j<N;j++){
			if(a[j]<a[p]){
				t=a[j];
				a[j]=a[p];
				a[p]=t;
			}
		}
	}
} 

int main(){
	int i=0;
	int a[N];
	printf("Please input six number\n");
	for(i=0;i<N;i++){
		scanf("%d",&a[i]);
	}
	select_sort(a);
	for(i=0;i<N;i++){
		printf("%d\t",a[i]);
	}
	return 0;
}
